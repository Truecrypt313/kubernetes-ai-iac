#!/usr/bin/env python3
"""Read-only Grafana inventory/configuration capture; not a database backup."""

import argparse
import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import urllib.parse
import urllib.request

REPO = Path(__file__).resolve().parents[2]
NODE = "kubernetes-ai-iac-control-plane"
NAMESPACE = "monitoring"


def command(*args):
    return subprocess.check_output(args)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--grafana-url", default="http://127.0.0.1:3000")
    args = parser.parse_args()
    url = urllib.parse.urlsplit(args.grafana_url)
    if url.scheme != "http" or url.hostname not in ["127.0.0.1", "localhost", "::1"] or url.username or url.password or url.path not in ["", "/"] or url.query or url.fragment:
        raise SystemExit("Use only the existing local HTTP port-forward")

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    os.umask(0o077)
    destination = args.output.expanduser().absolute()
    if destination.is_symlink() or destination.resolve().is_relative_to(REPO):
        raise SystemExit("Use a new private directory outside the repository")
    destination.mkdir(parents=True, mode=0o700, exist_ok=False)

    def write(name, data):
        with (destination / name).open("xb") as output:
            output.write(data)

    def save(name, value):
        write(name, (json.dumps(value, indent=2) + "\n").encode())

    def kube(*args):
        return json.loads(command("kubectl", "--kubeconfig=" + str(REPO / "cluster/kubeconfig"), *args, "-o", "json"))

    pod = kube("get", "pods", "-n", NAMESPACE, "-l", "app.kubernetes.io/name=grafana")["items"]
    if len(pod) != 1:
        raise SystemExit("Expected exactly one existing Grafana pod")
    pod = pod[0]
    secret = kube("get", "secret", "-n", NAMESPACE, "monitoring-grafana")
    username, password = (base64.b64decode(secret["data"][k]).decode() for k in ("admin-user", "admin-password"))
    authorization = "Basic " + base64.b64encode((username + ":" + password).encode()).decode()

    def api(path):
        request = urllib.request.Request(args.grafana_url.rstrip("/") + path, headers={"Authorization": authorization})
        with opener.open(request, timeout=30) as response:
            return json.load(response)

    dashboards = api("/api/search?type=dash-db&limit=1000")
    users = api("/api/users?perpage=1000")
    folders = api("/api/folders?limit=1000")
    if max(len(dashboards), len(users), len(folders)) >= 1000:
        raise SystemExit("Pagination required; do not accept a truncated inventory")
    org_users = api("/api/org/users")
    models = {d["uid"]: api("/api/dashboards/uid/" + d["uid"]) for d in dashboards}
    permissions = {d["uid"]: api("/api/dashboards/uid/" + d["uid"] + "/permissions") for d in dashboards}
    folder_permissions = {f["uid"]: api("/api/folders/" + f["uid"] + "/permissions") for f in folders}
    targets = api("/api/datasources/proxy/uid/prometheus/api/v1/targets?state=active")["data"]["activeTargets"]
    datasources = api("/api/datasources")
    baseline = {
        "captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "pod_uid": pod["metadata"]["uid"],
        "pod_name": pod["metadata"]["name"],
        "container_statuses": pod["status"]["containerStatuses"],
        "health": api("/api/health"), "dashboards": models,
        "dashboard_permissions": permissions, "folders": folders,
        "folder_permissions": folder_permissions, "users": users,
        "org_users": org_users, "datasources": datasources, "targets": targets,
        "org_preferences": api("/api/org/preferences"),
    }
    save("inventory.json", baseline)
    save("admin-secret.json", secret)
    save("pod.json", pod)
    save("deployment.json", kube("get", "deployment", "-n", NAMESPACE, "monitoring-grafana"))
    maps = kube("get", "configmaps", "-n", NAMESPACE)["items"]
    save("configmaps.json", [c for c in maps if c["metadata"]["name"].startswith("monitoring-grafana") or any(
        c["metadata"].get("labels", {}).get(k) == "1" for k in ("grafana_dashboard", "grafana_datasource")
    )])

    # Read the existing container's effective filesystem/env through the already
    # available kind-node Docker access; never copy the live database this way.
    status = next(c for c in pod["status"]["containerStatuses"] if c["name"] == "grafana")
    runtime = json.loads(command("docker", "exec", NODE, "crictl", "inspect", status["containerID"].split("://", 1)[1]))
    pid = int(runtime["info"]["pid"])

    def read_container(path):
        return command("docker", "exec", NODE, "/bin/cat", f"/proc/{pid}/root{path}")

    write("defaults.ini", read_container("/usr/share/grafana/conf/defaults.ini"))
    write("grafana.ini", read_container("/etc/grafana/grafana.ini"))
    environment = command("docker", "exec", NODE, "/bin/cat", f"/proc/{pid}/environ")
    save("runtime-env.json", dict(item.decode().split("=", 1) for item in environment.split(b"\0") if b"=" in item))
    save("runtime-argv.json", command("docker", "exec", NODE, "/bin/cat", f"/proc/{pid}/cmdline").decode().split("\0"))
    node = json.loads(command("docker", "inspect", NODE))[0]
    mounts = [m for m in node["Mounts"] if m["Type"] == "volume" and m["Destination"] == "/var"]
    if len(mounts) != 1:
        raise SystemExit("Unsupported kind storage layout; no backup helper was started")
    storage = next(v for v in pod["spec"]["volumes"] if v["name"] == "storage")
    storage_details = {"type": "emptyDir"}
    if "emptyDir" in storage:
        node_path = f"/var/lib/kubelet/pods/{pod['metadata']['uid']}/volumes/kubernetes.io~empty-dir/storage"
    elif "persistentVolumeClaim" in storage:
        claim_name = storage["persistentVolumeClaim"]["claimName"]
        claim = kube("get", "pvc", "-n", NAMESPACE, claim_name)
        if claim["status"]["phase"] != "Bound":
            raise SystemExit("Grafana data PVC must be Bound before capture")
        volume = kube("get", "pv", claim["spec"]["volumeName"])
        if volume["spec"]["claimRef"]["uid"] != claim["metadata"]["uid"]:
            raise SystemExit("Grafana PVC/PV ownership mismatch")
        path = volume["spec"].get("hostPath", volume["spec"].get("local", {})).get("path")
        if not path or not path.startswith("/var/"):
            raise SystemExit("Unsupported kind PVC storage mapping")
        node_path = path
        storage_details = {"type": "persistentVolumeClaim", "claim": claim_name,
                           "pvc_uid": claim["metadata"]["uid"], "pv": volume["metadata"]["name"]}
        save("data-pvc.json", claim)
        save("data-pv.json", volume)
    else:
        raise SystemExit("Unsupported Grafana data volume; no database copied")
    command("docker", "exec", NODE, "/usr/bin/test", "-d", node_path)
    save("source.json", {
        "pod_uid": pod["metadata"]["uid"], "node_path": node_path,
        "host_path": str(Path(mounts[0]["Source"]) / node_path.removeprefix("/var/")),
        "helper_image": next(c["imageID"] for c in pod["status"]["containerStatuses"] if c["name"] == "grafana-sc-dashboard"),
        "grafana_image": status["imageID"],
        "storage": storage_details,
    })
    save("inventory-manifest.json", {
        "database_backup_complete": False, "restore_test_complete": False,
        "reason": "Consistent database capture and isolated container test require separate approval",
        "files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in destination.iterdir() if p.is_file()},
    })
    print(json.dumps({
        "output": str(destination), "dashboards": len(dashboards), "users": len(users),
        "org_roles": sorted(u["role"] for u in org_users), "folders": len(folders),
        "datasources": len(datasources), "targets": len(targets),
        "targets_up": sum(t["health"] == "up" for t in targets),
        "database_backup_complete": False,
    }))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Prepare private restore files and a reviewable Docker command; never start it."""

import argparse
import hashlib
import json
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--restore", type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    bundle = args.bundle.expanduser().resolve()
    restore = args.restore.expanduser().resolve()
    if bundle.is_relative_to(REPO) or restore.is_relative_to(REPO):
        raise SystemExit("No backup/restore data inside the repository")
    result = json.loads((restore / "verification.json").read_text())
    if result.get("sqlite_integrity") != "ok":
        raise SystemExit("Offline verification must pass first")
    manifest = json.loads((bundle / "inventory-manifest.json").read_text())
    for name, digest in manifest["files"].items():
        if hashlib.sha256((bundle / name).read_bytes()).hexdigest() != digest:
            raise SystemExit("Configuration/inventory checksum mismatch")
    env = json.loads((bundle / "runtime-env.json").read_text())
    argv = json.loads((bundle / "runtime-argv.json").read_text())
    if any(k.startswith("GF_") and k.endswith("__FILE") for k in env) or any("security.secret_key=" in a for a in argv):
        raise SystemExit("File/CLI secrets need an explicitly reviewed restoration mapping")

    def write(path, data):
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        with path.open("xb") as output:
            output.write(data)

    config = restore / "config"
    write(config / "grafana.ini", (bundle / "grafana.ini").read_bytes())
    write(config / "defaults.ini", (bundle / "defaults.ini").read_bytes())
    for folder in ["dashboards", "provisioning/datasources", "provisioning/dashboards"]:
        (config / folder).mkdir(parents=True, mode=0o700, exist_ok=True)
    for item in json.loads((bundle / "configmaps.json").read_text()):
        labels = item["metadata"].get("labels", {})
        name = item["metadata"]["name"]
        folder = None
        if labels.get("grafana_dashboard") == "1":
            folder = "dashboards"
        elif labels.get("grafana_datasource") == "1":
            folder = "provisioning/datasources"
        elif name == "monitoring-grafana-config-dashboards":
            folder = "provisioning/dashboards"
        if folder:
            for key, value in item.get("data", {}).items():
                if key != Path(key).name or key in [".", ".."]:
                    raise SystemExit("Unsafe provisioning filename")
                write(config / folder / key, value.encode())
    values = {k: v for k, v in env.items() if k.startswith("GF_")}
    values["GF_PATHS_LOGS"] = "/tmp/grafana-logs"
    if any("\n" in v or "\r" in v for v in values.values()):
        raise SystemExit("Multiline environment secret needs explicit restoration handling")
    write(config / "runtime.env", "".join(k + "=" + v + "\n" for k, v in sorted(values.items())).encode())
    source = json.loads((bundle / "source.json").read_text())
    uid, gid = os.getuid(), os.getgid()
    if uid == 0:
        raise SystemExit("Run preparation as the regular host user")
    args = ["docker", "run", "--detach", "--name", "grafana-restore-phase1", "--pull=never",
            "--network=none", "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges:true",
            "--user", f"{uid}:{gid}", "--pids-limit=128", "--memory=512m", "--cpus=1",
            "--env-file", str(config / "runtime.env")]
    for path in ["/tmp", "/var/lib/grafana-search"]:
        args += ["--tmpfs", f"{path}:rw,noexec,nosuid,nodev,size=128m,mode=0700,uid={uid},gid={gid}"]
    for origin, target, readonly in [
        (restore / "data", "/var/lib/grafana", False),
        (config / "grafana.ini", "/etc/grafana/grafana.ini", True),
        (config / "defaults.ini", "/usr/share/grafana/conf/defaults.ini", True),
        (config / "provisioning", "/etc/grafana/provisioning", True),
        (config / "dashboards", "/tmp/dashboards", True),
    ]:
        args += ["--mount", f"type=bind,src={origin},dst={target}" + (",readonly" if readonly else "")]
    args.append(source["grafana_image"])
    write(restore / "restore-command.json", (json.dumps(args, indent=2) + "\n").encode())
    print("Prepared private configuration and restore-command.json; no container started")


if __name__ == "__main__":
    main()

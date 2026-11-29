#!/usr/bin/env python3
"""Inspect kindnet without changes; --run-probe creates only disposable test pods/policies."""

import argparse
import json
from pathlib import Path
import subprocess
import time
import uuid


ROOT = Path(__file__).resolve().parents[1]
KUBECTL = ["kubectl", "--kubeconfig", str(ROOT / "cluster/kubeconfig"), "--context", "kind-kubernetes-ai-iac"]


def kubectl(*args, body=None):
    return subprocess.check_output(
        KUBECTL + list(args), input=json.dumps(body).encode() if body else None
    )


def inspect():
    ds = json.loads(kubectl("-n", "kube-system", "get", "daemonset/kindnet", "-o", "json"))
    print("CNI image:", ds["spec"]["template"]["spec"]["containers"][0]["image"], flush=True)
    rules = subprocess.check_output([
        "docker", "exec", "kubernetes-ai-iac-control-plane",
        "nft", "list", "table", "inet", "kindnet-network-policies",
    ]).decode()
    queues = subprocess.check_output([
        "docker", "exec", "kubernetes-ai-iac-control-plane",
        "cat", "/proc/net/netfilter/nfnetlink_queue",
    ]).decode()
    assert "queue flags bypass to 101" in rules, "Expected policy hooks missing"
    assert any(line.split()[0] == "101" for line in queues.splitlines()), "Policy queue 101 has no listener"
    print("NetworkPolicy hooks and queue 101 listener present (fail-open implementation).", flush=True)


def probe():
    namespace = "ai-netpol-check-" + uuid.uuid4().hex[:8]
    deployment = json.loads(kubectl("-n", "ai", "get", "deployment/open-webui", "-o", "json"))
    image = deployment["spec"]["template"]["spec"]["containers"][0]["image"]
    server = """from http.server import BaseHTTPRequestHandler, HTTPServer
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'OK')
HTTPServer(('0.0.0.0',8080),Handler).serve_forever()
"""
    created = False
    try:
        kubectl("create", "-f", "-", body={
            "apiVersion": "v1", "kind": "Namespace", "metadata": {
                "name": namespace,
                "labels": {"app.kubernetes.io/managed-by": "ai-netpol-check"},
            },
        })
        created = True
        for name in ("server", "allowed", "denied"):
            kubectl("-n", namespace, "create", "-f", "-", body={
                "apiVersion": "v1", "kind": "Pod",
                "metadata": {"name": name, "labels": {"probe": name}},
                "spec": {
                    "automountServiceAccountToken": False,
                    "restartPolicy": "Never",
                    "securityContext": {"runAsNonRoot": True, "runAsUser": 65532, "seccompProfile": {"type": "RuntimeDefault"}},
                    "containers": [{
                        "name": name, "image": image, "imagePullPolicy": "IfNotPresent",
                        "command": ["python3", "-c", server if name == "server" else "import time; time.sleep(600)"],
                        "workingDir": "/tmp",
                        "resources": {"requests": {"cpu": "10m", "memory": "32Mi"}, "limits": {"cpu": "100m", "memory": "128Mi"}},
                        "securityContext": {"allowPrivilegeEscalation": False, "capabilities": {"drop": ["ALL"]}},
                    }],
                },
            })
        kubectl("-n", namespace, "wait", "--for=condition=Ready", "pods", "--all", "--timeout=120s")
        target = json.loads(kubectl("-n", namespace, "get", "pod/server", "-o", "json"))["status"]["podIP"]

        def expect(client, allowed):
            code = "import urllib.request; urllib.request.urlopen(" + repr("http://" + target + ":8080") + ",timeout=2).read()"
            deadline = time.monotonic() + 35
            matches = 0
            while time.monotonic() < deadline:
                result = subprocess.run(KUBECTL + ["-n", namespace, "exec", client, "--", "python3", "-c", code], capture_output=True)
                matches = matches + 1 if (result.returncode == 0) == allowed else 0
                if matches == 3:
                    return
                time.sleep(1)
            raise RuntimeError("NetworkPolicy probe failed: " + client + ", expected " + ("allow" if allowed else "deny"))

        expect("allowed", True)
        expect("denied", True)
        policy = {
            "apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
            "metadata": {"name": "server-ingress", "namespace": namespace},
            "spec": {"podSelector": {"matchLabels": {"probe": "server"}}, "policyTypes": ["Ingress"], "ingress": []},
        }
        kubectl("create", "-f", "-", body=policy)
        expect("allowed", False)
        expect("denied", False)
        policy["spec"]["ingress"] = [{"from": [{"podSelector": {"matchLabels": {"probe": "allowed"}}}], "ports": [{"protocol": "TCP", "port": 8080}]}]
        current = json.loads(kubectl("-n", namespace, "get", "networkpolicy/server-ingress", "-o", "json"))
        policy["metadata"]["resourceVersion"] = current["metadata"]["resourceVersion"]
        kubectl("replace", "-f", "-", body=policy)
        expect("allowed", True)
        expect("denied", False)
        kubectl("create", "-f", "-", body={
            "apiVersion": "networking.k8s.io/v1", "kind": "NetworkPolicy",
            "metadata": {"name": "client-egress", "namespace": namespace},
            "spec": {"podSelector": {"matchLabels": {"probe": "allowed"}}, "policyTypes": ["Egress"], "egress": []},
        })
        expect("allowed", False)
        kubectl("-n", namespace, "delete", "networkpolicy/client-egress")
        expect("allowed", True)
        print("PASS: baseline, ingress deny, selective allow and egress deny; existing workloads untouched.", flush=True)
    finally:
        if created:
            kubectl("delete", "namespace", namespace, "--wait=true", "--timeout=60s")
            print("Disposable test namespace removed.", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-probe", action="store_true", help="Creates and removes a test namespace, three temporary pods and two policies; requires separate change approval.")
    args = parser.parse_args()
    inspect()
    if args.run_probe:
        probe()
    else:
        print("Read-only inspection complete. Traffic enforcement is NOT empirically verified; --run-probe requires approval.")

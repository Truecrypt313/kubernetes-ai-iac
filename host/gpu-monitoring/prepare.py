#!/usr/bin/env python3
"""Verify/stage the pinned host exporter and render units; never install or start it."""

import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import platform
import re
import stat
import subprocess
import sys
import tarfile
import urllib.request


VERSION = "2.0.0"
ARCHIVE = f"nvidia_gpu_exporter_{VERSION}_linux_x86_64.tar.gz"
ARCHIVE_SHA256 = "8305b3d92261b730f9c2980be114c957e374a526b8e217baf229bcc42ae26249"
CHECKSUMS_SHA256 = "e3f40bbba98310b643975c5ba709b0e991ab074d940fa4c5fd1452f0f55eb93f"
BINARY_SHA256 = "6dd173626fe92ba5197a0aa0f9f69d1a2df21c207f3cf3530eb11bbaf96bb894"
RELEASE = f"https://github.com/utkuozdemir/nvidia_gpu_exporter/releases/download/v{VERSION}"
SOURCE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def output(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT).strip()


def verified_download(directory, name, digest):
    path = directory / name
    data = path.read_bytes() if path.exists() else urllib.request.urlopen(
        f"{RELEASE}/{name}", timeout=60
    ).read()
    require(hashlib.sha256(data).hexdigest() == digest, f"SHA256 mismatch: {name}")
    path.write_bytes(data)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True, help="User-owned staging directory")
    parser.add_argument("--write-terraform-input", action="store_true", help="Write only the discovered public gateway to ignored apps/gpu-monitoring.auto.tfvars.json")
    args = parser.parse_args()
    require(os.geteuid() != 0, "Run preparation as your regular user, without sudo.")
    require(sys.platform == "linux" and platform.machine() == "x86_64", "This artifact targets Linux x86_64.")
    libc = output("getconf", "GNU_LIBC_VERSION").split()[-1]
    require(tuple(map(int, libc.split(".")[:2])) >= (2, 34), "glibc >= 2.34 required.")

    network = json.loads(output("docker", "network", "inspect", "kind"))[0]
    require(network["Driver"] == "bridge", "Expected the existing kind bridge network.")
    require(any(c["Name"] == "kubernetes-ai-iac-control-plane" for c in network["Containers"].values()), "Expected kind node is not on this network.")
    ipv4 = [c for c in network["IPAM"]["Config"] if ipaddress.ip_network(c["Subnet"]).version == 4]
    require(len(ipv4) == 1, "Expected one IPv4 subnet on the kind network.")
    subnet = ipaddress.ip_network(ipv4[0]["Subnet"])
    gateway = ipaddress.ip_address(ipv4[0]["Gateway"])
    private = [ipaddress.ip_network(c) for c in ["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]]
    require(gateway in subnet and any(gateway in c for c in private), "Gateway must belong to the private kind IPv4 subnet.")
    interface = network.get("Options", {}).get("com.docker.network.bridge.name") or "br-" + network["Id"][:12]
    require(re.fullmatch(r"[A-Za-z0-9_.-]{1,15}", interface), "Unexpected bridge interface name.")
    addresses = json.loads(output("ip", "-json", "address", "show", "dev", interface))
    require(any(a.get("local") == str(gateway) for link in addresses for a in link["addr_info"]), "Gateway is not assigned to the discovered bridge.")
    for name in ["/dev/nvidia0", "/dev/nvidiactl"]:
        device = Path(name).stat()
        require(stat.S_ISCHR(device.st_mode), f"Not a character device: {name}")
        require(device.st_mode & 0o006 == 0o006, f"{name} is not accessible to a new unprivileged user; review existing group permissions, do not change driver/device modes.")

    os.umask(0o077)
    stage = args.output_dir.expanduser().absolute()
    require(not stage.is_symlink(), "Staging directory must not be a symlink.")
    stage.mkdir(parents=True, mode=0o700, exist_ok=True)
    require(stage.stat().st_uid == os.getuid(), "Staging directory must belong to the current user.")
    stage.chmod(0o700)
    checksums = verified_download(stage, "checksums.txt", CHECKSUMS_SHA256).decode()
    expected = next((line.split()[0] for line in checksums.splitlines() if line.split()[-1].lstrip("*") == ARCHIVE), None)
    require(expected == ARCHIVE_SHA256, "Archive is not pinned in the verified upstream checksum list.")
    verified_download(stage, ARCHIVE, ARCHIVE_SHA256)
    with tarfile.open(stage / ARCHIVE) as archive:
        members = {member.name: member for member in archive.getmembers()}
        require(set(members) == {"LICENSE", "nvidia_gpu_exporter"} and all(m.isfile() for m in members.values()), "Unexpected archive members.")
        binary = archive.extractfile(members["nvidia_gpu_exporter"]).read()
        require(hashlib.sha256(binary).hexdigest() == BINARY_SHA256, "Binary SHA256 mismatch.")
        (stage / "nvidia_gpu_exporter").write_bytes(binary)
        (stage / "LICENSE").write_bytes(archive.extractfile(members["LICENSE"]).read())
    (stage / "nvidia_gpu_exporter").chmod(0o700)
    version = output(str(stage / "nvidia_gpu_exporter"), "--version")
    require("version 2.0.0 " in version, "Unexpected binary version.")
    for name in ["nvidia-gpu-exporter.service", "nvidia-gpu-exporter.sysusers.conf"]:
        (stage / name).write_bytes((SOURCE / name).read_bytes())
    socket = (SOURCE / "nvidia-gpu-exporter.socket.in").read_text().replace("@KIND_GATEWAY@", str(gateway)).replace("@KIND_INTERFACE@", interface)
    require("@KIND_" not in socket, "Unresolved socket template.")
    (stage / "nvidia-gpu-exporter.socket").write_text(socket)
    (stage / "verified.json").write_text(json.dumps({
        "version": VERSION, "archive_sha256": ARCHIVE_SHA256, "binary_sha256": BINARY_SHA256,
        "kind_network_id": network["Id"], "kind_interface": interface,
        "kind_gateway": str(gateway), "kind_subnet": str(subnet), "target": f"{gateway}:9835",
    }, indent=2) + "\n")
    if args.write_terraform_input:
        path = SOURCE.parents[1] / "apps/gpu-monitoring.auto.tfvars.json"
        require(not path.is_symlink(), "Local Terraform input must not be a symlink.")
        values = json.loads(path.read_text()) if path.exists() else {}
        values["gpu_exporter_host_address"] = str(gateway)
        path.write_text(json.dumps(values, indent=2) + "\n")
        path.chmod(0o600)
    print(f"Verified v{VERSION}; prepared {stage}; private target {gateway}:9835 on {interface}.")
    print("Preparation only: no user created, unit installed, socket bound, service started, firewall changed or Terraform applied.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Approved one-shot Grafana migration helper; no Kubernetes API or network use.

Run only in the reviewed temporary Pod. /source is read-only, /lock/grafana.db
is the sole writable source file, /target is the existing PVC. The lock holder
must never open the database through another file descriptor: POSIX file locks
can be lost when a process closes a descriptor for the same inode. Audits and
SQLite backup therefore run in separate processes.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import signal
import sqlite3
import sys
import tarfile
import time


def save(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, sort_keys=True))
    temporary.replace(path)


def state(control):
    result = json.loads((control / "state.json").read_text())
    if not result["locked"] or time.time() - result["heartbeat"] > 5:
        raise RuntimeError("Live source write fence is required")
    return result


def blocked(lock):
    connection = sqlite3.connect(lock.as_uri() + "?mode=rw", uri=True, timeout=0.2)
    try:
        try:
            connection.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                raise
            return True
        connection.rollback()
        raise RuntimeError("Source is not fenced: a second writer acquired its lock")
    finally:
        connection.close()


def hold(source, lock, control):
    stopping = False

    def stop(signum, frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    connection = None
    result = {"locked": False, "pid": os.getpid(), "phase": "waiting"}
    began = time.monotonic()
    try:
        while not stopping and not (control / "release").exists():
            if connection is None and (control / "acquire").exists():
                original, mounted = (source / "grafana.db").stat(), lock.stat()
                if (original.st_dev, original.st_ino) != (mounted.st_dev, mounted.st_ino):
                    raise RuntimeError("Lock mount does not refer to the source database inode")
                connection = sqlite3.connect(lock.as_uri() + "?mode=rw", uri=True, timeout=10)
                if connection.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
                    raise RuntimeError("Only the reviewed DELETE journal mode is supported")
                connection.execute("BEGIN IMMEDIATE")
                result.update(locked=True, phase="reserved", acquired=time.time(),
                              device=original.st_dev, inode=original.st_ino)
            if connection is not None and not connection.in_transaction:
                raise RuntimeError("Source transaction lock was lost")
            if time.monotonic() - began > 3600:
                raise TimeoutError("Migration helper lifetime exceeded one hour")
            result["heartbeat"] = time.time()
            save(control / "state.json", result)
            time.sleep(0.5)
    finally:
        if connection is not None:
            connection.rollback()
            connection.close()
        result.update(locked=False, phase="released", heartbeat=time.time())
        save(control / "state.json", result)


def audit(source, lock, control):
    state(control)
    blocked(lock)
    files = {}
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise RuntimeError("Source contains an unhandled symlink")
        if path.name in {"grafana.db-wal", "grafana.db-shm", "grafana.db-journal"} and path.parent == source:
            raise RuntimeError("Unexpected source database journal file")
        if path.is_file():
            info = path.stat()
            files[str(path.relative_to(source))] = {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "mode": info.st_mode & 0o777, "uid": info.st_uid, "gid": info.st_gid,
            }
    blocked(lock)
    state(control)
    return {"files": files, "second_writer_blocked": True}


def verify(target, manifest):
    info = target.stat()
    if (info.st_uid, info.st_gid, info.st_mode & 0o777) != (472, 472, 0o700):
        raise RuntimeError("Target directory must be owned by 472:472 with mode 0700")
    expected = {name.removeprefix("data/"): digest for name, digest in manifest["files"].items()}
    actual = {str(p.relative_to(target)): p for p in target.rglob("*") if p.is_file()}
    if actual.keys() != expected.keys():
        raise RuntimeError("Target file inventory differs from the verified snapshot")
    for name, path in actual.items():
        info = path.stat()
        if path.is_symlink() or info.st_uid != 472 or info.st_gid != 472:
            raise RuntimeError("Incorrect target owner or symlink")
        if info.st_mode & 0o777 not in {0o600, 0o700}:
            raise RuntimeError("Incorrect target file permissions")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected[name]:
            raise RuntimeError("Target checksum mismatch")
    for path in target.rglob("*"):
        if path.is_dir() and (path.stat().st_uid != 472 or path.stat().st_gid != 472 or path.stat().st_mode & 0o777 != 0o700):
            raise RuntimeError("Incorrect target directory ownership/permissions")
    connection = sqlite3.connect((target / "grafana.db").as_uri() + "?mode=ro", uri=True)
    try:
        if connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or connection.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("Target SQLite integrity failure")
        for name, count in manifest["table_counts"].items():
            if connection.execute('SELECT count(*) FROM "' + name.replace('"', '""') + '"').fetchone()[0] != count:
                raise RuntimeError("Target SQLite table count mismatch")
    finally:
        connection.close()
    return {"integrity": "ok", "files_verified": len(expected), "tables_verified": len(manifest["table_counts"]), "uid": 472, "gid": 472}


def stage(target, lock, control):
    state(control)
    blocked(lock)
    info = target.stat()
    if (info.st_uid, info.st_gid, info.st_mode & 0o777) != (472, 472, 0o700):
        raise RuntimeError("Refuse to stage into a PVC root without reviewed ownership/permissions")
    if list(target.iterdir()):
        raise RuntimeError("Refuse to overwrite nonempty PVC")
    staging = target / ".grafana-migration-staging"
    staging.mkdir(mode=0o700)
    seen = set()
    manifest = None
    with tarfile.open(fileobj=sys.stdin.buffer, mode="r|*") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            if not member.isfile() or path.is_absolute() or ".." in path.parts or member.name in seen or member.size > 1024**3:
                raise RuntimeError("Unsafe or duplicate archive member")
            seen.add(member.name)
            data = archive.extractfile(member).read()
            if member.name == "snapshot-manifest.json":
                manifest = json.loads(data)
                continue
            if len(path.parts) < 2 or path.parts[0] != "data":
                raise RuntimeError("Unexpected archive member")
            destination = staging.joinpath(*path.parts[1:])
            destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with destination.open("xb") as output:
                output.write(data)
            destination.chmod(0o700 if member.mode & 0o111 else 0o600)
    if not manifest or manifest["method"] != "sqlite-online-backup-api" or seen != set(manifest["files"]) | {"snapshot-manifest.json"}:
        raise RuntimeError("Incomplete snapshot")
    # mkdir(parents=True) honors umask but does not propagate an explicit mode.
    for directory in staging.rglob("*"):
        if directory.is_dir():
            directory.chmod(0o700)
    verify(staging, manifest)
    blocked(lock)
    state(control)
    for item in staging.iterdir():
        item.rename(target / item.name)
    staging.rmdir()
    save(control / "snapshot-manifest.json", manifest)
    return verify(target, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["hold", "acquire", "release", "status", "audit", "stage", "verify"])
    args = parser.parse_args()
    os.umask(0o077)
    source, lock, target, control = Path("/source"), Path("/lock/grafana.db"), Path("/target"), Path("/control")
    if args.mode == "hold":
        hold(source, lock, control)
        return
    if args.mode in {"acquire", "release"}:
        (control / args.mode).touch(exist_ok=False)
        return
    if args.mode == "status":
        print((control / "state.json").read_text())
        return
    result = audit(source, lock, control) if args.mode == "audit" else stage(target, lock, control) if args.mode == "stage" else verify(target, json.loads((control / "snapshot-manifest.json").read_text()))
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Stream a verified SQLite online snapshot and stable data files as a tar archive.

Intended for a separately approved, network-isolated helper with /source read-only
and /work on tmpfs. Never run against production before approval.
"""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tarfile
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("/source"))
    parser.add_argument("--work", type=Path, default=Path("/work"))
    args = parser.parse_args()
    os.umask(0o077)
    source = args.source.resolve()
    work = args.work.resolve()
    if source == work or work.is_relative_to(source):
        raise SystemExit("Snapshot destination must be separate from source")
    excluded = {"grafana.db", "grafana.db-wal", "grafana.db-shm", "grafana.db-journal"}

    def files():
        result = {}
        for path in source.rglob("*"):
            if path.parent == source and path.name in excluded:
                continue
            if path.is_symlink():
                raise RuntimeError("Symlink requires explicit backup handling; aborting")
            if path.is_file():
                result[path.relative_to(source).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        return result

    before = files()
    target = work / "grafana.db"
    if target.exists():
        raise SystemExit("Refuse to overwrite an existing snapshot")
    started = time.monotonic()

    def progress(status, remaining, total):
        if time.monotonic() - started > 60:
            raise TimeoutError("SQLite backup exceeded its bounded collection window")

    src = sqlite3.connect((source / "grafana.db").as_uri() + "?mode=ro", uri=True, timeout=5)
    dst = sqlite3.connect(target)
    try:
        src.backup(dst, pages=128, progress=progress, sleep=0.1)
        dst.execute("PRAGMA journal_mode=DELETE")
        integrity = dst.execute("PRAGMA integrity_check").fetchall()
        foreign_keys = dst.execute("PRAGMA foreign_key_check").fetchall()
        if integrity != [("ok",)] or foreign_keys:
            raise RuntimeError("Snapshot failed SQLite integrity/foreign-key validation")
        tables = [r[0] for r in dst.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        counts = {name: dst.execute('SELECT count(*) FROM "' + name.replace('"', '""') + '"').fetchone()[0] for name in tables}
    finally:
        dst.close()
        src.close()
    if before != files():
        raise RuntimeError("Non-database files changed while capturing; retry without admin changes")
    hashes = {"data/" + name: digest for name, digest in before.items()}
    hashes["data/grafana.db"] = hashlib.sha256(target.read_bytes()).hexdigest()
    manifest = json.dumps({"method": "sqlite-online-backup-api", "sqlite_version": sqlite3.sqlite_version,
                           "integrity_check": "ok", "foreign_key_errors": 0, "table_counts": counts,
                           "files": hashes}, indent=2).encode()
    with tarfile.open(fileobj=sys.stdout.buffer, mode="w|") as archive:
        archive.add(target, arcname="data/grafana.db", recursive=False)
        for name in before:
            path = source / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != before[name]:
                raise RuntimeError("Data file changed before archive capture")
            archive.add(path, arcname="data/" + name, recursive=False)
        if before != files():
            raise RuntimeError("Data files changed during archive capture")
        entry = tarfile.TarInfo("snapshot-manifest.json")
        entry.mode = 0o600
        entry.size = len(manifest)
        archive.addfile(entry, io.BytesIO(manifest))


if __name__ == "__main__":
    main()

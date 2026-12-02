#!/usr/bin/env python3
"""Restore a snapshot into a new private host directory and verify it offline.

This verifies SQLite and archive integrity, not a running Grafana restoration.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sqlite3
import tarfile

REPO = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    os.umask(0o077)
    destination = args.output.expanduser().absolute()
    if destination.is_symlink() or destination.resolve().is_relative_to(REPO):
        raise SystemExit("Restore only into a new private directory outside the repository")
    destination.mkdir(parents=True, mode=0o700, exist_ok=False)
    with tarfile.open(args.archive) as archive:
        members = archive.getmembers()
        names = [m.name for m in members]
        if len(set(names)) != len(names):
            raise SystemExit("Duplicate archive entries")
        for member in members:
            path = PurePosixPath(member.name)
            if not member.isfile() or path.is_absolute() or ".." in path.parts or not path.parts:
                raise SystemExit("Unsafe archive member")
            if member.size > 1024 ** 3 or not (member.name == "snapshot-manifest.json" or path.parts[0] == "data"):
                raise SystemExit("Unexpected archive member")
        manifest = json.load(archive.extractfile("snapshot-manifest.json"))
        if manifest.get("method") != "sqlite-online-backup-api" or manifest.get("integrity_check") != "ok" or manifest.get("foreign_key_errors") != 0:
            raise SystemExit("Archive does not document a verified online SQLite snapshot")
        if set(names) != set(manifest["files"]) | {"snapshot-manifest.json"}:
            raise SystemExit("Incomplete archive")
        for member in members:
            data = archive.extractfile(member).read()
            if member.name != "snapshot-manifest.json" and hashlib.sha256(data).hexdigest() != manifest["files"][member.name]:
                raise SystemExit("Archive checksum mismatch")
            path = destination / member.name
            path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
            with path.open("xb") as output:
                output.write(data)
            path.chmod(0o700 if member.mode & 0o111 else 0o600)
    db = sqlite3.connect((destination / "data/grafana.db").as_uri() + "?mode=ro", uri=True)
    try:
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or db.execute("PRAGMA foreign_key_check").fetchall():
            raise SystemExit("Restored SQLite integrity check failed")
        counts = {name: db.execute('SELECT count(*) FROM "' + name.replace('"', '""') + '"').fetchone()[0]
                  for name in manifest["table_counts"]}
        if counts != manifest["table_counts"]:
            raise SystemExit("Restored table counts differ")
    finally:
        db.close()
    result = {"sqlite_integrity": "ok", "archive_files": len(manifest["files"]),
              "tables_checked": len(counts), "grafana_runtime_restore_test": "not performed"}
    with (destination / "verification.json").open("x") as output:
        json.dump(result, output, indent=2)
    print(json.dumps(result))


if __name__ == "__main__":
    main()

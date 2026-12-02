#!/usr/bin/env python3
"""Read-only source guard, based on the approved source-watch-proposed.py.

Run in a separate process from the SQLite lock holder. A writable-open close
alone is informational. Content/namespace changes, unexplained watch loss and
queue overflow fail. After a controlled Recreate, only source-volume teardown
observed after all recorded source containers exited can be explained away.
Retained file/directory descriptors still verify bytes and permissions then.
"""

import ctypes
import hashlib
import json
import os
from pathlib import Path
import select
import struct
import time

MODIFY, ATTRIB, CLOSE_WRITE = 0x2, 0x4, 0x8
MOVED_FROM, MOVED_TO, CREATE = 0x40, 0x80, 0x100
DELETE, DELETE_SELF, MOVE_SELF = 0x200, 0x400, 0x800
UNMOUNT, OVERFLOW, IGNORED = 0x2000, 0x4000, 0x8000


def save(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, sort_keys=True))
    temporary.replace(path)


def digest(handle):
    result = hashlib.sha256()
    os.lseek(handle, 0, os.SEEK_SET)
    while True:
        data = os.read(handle, 1024 * 1024)
        if not data:
            break
        result.update(data)
    return result.hexdigest()


def metadata(handle):
    info = os.fstat(handle)
    return info.st_uid, info.st_gid, info.st_mode & 0o777


def main(source=Path("/source"), control=Path("/control")):
    os.umask(0o077)
    libc = ctypes.CDLL(None, use_errno=True)
    descriptor = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    if descriptor < 0:
        raise RuntimeError("inotify unavailable")
    mask = MODIFY | ATTRIB | CLOSE_WRITE | MOVED_FROM | MOVED_TO | CREATE | DELETE | DELETE_SELF | MOVE_SELF
    directories = [source, *sorted(p for p in source.rglob("*") if p.is_dir())]
    watches, directory_handles = {}, {}
    for path in directories:
        if path.is_symlink():
            raise RuntimeError("Unhandled source directory symlink")
        watch = libc.inotify_add_watch(descriptor, os.fsencode(path), mask)
        if watch < 0:
            raise RuntimeError("Cannot watch source directory")
        watches[watch] = path
        handle = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        directory_handles[str(path)] = (handle, metadata(handle))
    pinned = {}
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise RuntimeError("Unhandled source symlink")
        if path.is_file():
            handle = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
            pinned[str(path.relative_to(source))] = {"fd": handle, "sha256": digest(handle), "metadata": metadata(handle)}

    baseline = {name: {k: v for k, v in item.items() if k != "fd"} for name, item in pinned.items()}
    save(control / "watch-baseline.json", baseline)
    started = time.time_ns()
    violations, teardown, close_events, attributes = [], [], [], []
    deleted_watches = set()
    events_seen = 0

    def consume():
        nonlocal events_seen
        while True:
            try:
                data = os.read(descriptor, 1024 * 1024)
            except BlockingIOError:
                return
            if not data:
                raise RuntimeError("Unexpected inotify EOF")
            offset = 0
            while offset < len(data):
                if len(data) - offset < 16:
                    raise RuntimeError("Incomplete inotify event")
                watch, event_mask, cookie, length = struct.unpack_from("iIII", data, offset)
                offset += 16
                if offset + length > len(data):
                    raise RuntimeError("Truncated inotify event")
                name = data[offset:offset + length].rstrip(bytes([0])).decode()
                offset += length
                events_seen += 1
                event = {"watch": watch, "directory": str(watches.get(watch, "")), "name": name,
                         "mask": event_mask, "observed_ns": time.time_ns()}
                armed = (control / "cutover-armed.json").exists()
                if event_mask & CLOSE_WRITE:
                    close_events.append(event)
                if event_mask & (MODIFY | MOVED_FROM | MOVED_TO | CREATE | OVERFLOW | UNMOUNT):
                    violations.append(event)
                if watch not in watches and not event_mask & OVERFLOW:
                    violations.append(event)
                if event_mask & DELETE_SELF:
                    deleted_watches.add(watch)
                if event_mask & (DELETE | DELETE_SELF | MOVE_SELF):
                    (teardown if armed and not event_mask & MOVE_SELF else violations).append(event)
                if event_mask & IGNORED:
                    (teardown if armed and watch in deleted_watches else violations).append(event)
                if event_mask & ATTRIB:
                    attributes.append(event)
                    # Directory/link cleanup may emit metadata notifications after
                    # source exit. Owner/mode identity remains mandatory below.
                    (teardown if armed else violations).append(event)

    def heartbeat(phase):
        if violations:
            save(control / "watch-violation.json", violations)
        save(control / "watch-state.json", {"phase": phase, "heartbeat_ns": time.time_ns(),
             "pinned_files": len(pinned), "violations": len(violations), "pending_teardown": len(teardown)})

    save(control / "watch-ready.json", {"pinned_files": len(pinned), "directories_watched": len(watches), "started_ns": started})
    print(json.dumps({"watch": "ready", "pinned_files": len(pinned), "directories": len(watches)}), flush=True)
    # Kept separate for deterministic local tests of ignored-watch/overflow paths.
    heartbeat("monitoring")
    while not (control / "watch-stop").exists():
        if select.select([descriptor], [], [], 0.1)[0]:
            consume()
        heartbeat("monitoring")
        if time.time_ns() - started > 3300 * 10**9:
            raise TimeoutError("Source watcher timeout")
    consume()
    if teardown:
        proof_path = control / "source-processes-stopped.json"
        if not proof_path.exists():
            raise RuntimeError("Source deletion/watch loss without proof of complete source shutdown")
        proof = json.loads(proof_path.read_text())
        armed = json.loads((control / "cutover-armed.json").read_text())
        if proof["old_pod_uid"] != armed["old_pod_uid"]:
            raise RuntimeError("Source shutdown proof has a different Pod UID")
        containers = proof["containers"]
        if {c["id"] for c in containers} != set(armed["container_ids"]) or not containers:
            raise RuntimeError("Incomplete source container shutdown proof")
        if any(c["state"] != "CONTAINER_EXITED" or c["finishedAt"] <= 0 for c in containers):
            raise RuntimeError("Source containers still running")
        exited = max(c["finishedAt"] for c in containers)
        if any(event["observed_ns"] < exited for event in teardown):
            raise RuntimeError("Source deletion/metadata event observed before source shutdown")
    for name, item in pinned.items():
        if digest(item["fd"]) != item["sha256"] or metadata(item["fd"]) != item["metadata"]:
            raise RuntimeError("Source bytes or permissions changed: " + name)
    for handle, expected in directory_handles.values():
        if metadata(handle) != expected:
            raise RuntimeError("Source directory permissions changed")
    report = {"source_pinned_files": len(pinned), "directories_verified": len(directory_handles),
              "bytes_and_permissions_unchanged": True, "violations": violations,
              "close_write_events": close_events, "explained_teardown_events": teardown,
              "inotify_events": events_seen, "started_ns": started, "finished_ns": time.time_ns()}
    save(control / "watch-result.json", report)
    heartbeat("finished")
    for item in pinned.values():
        os.close(item["fd"])
    for handle, expected in directory_handles.values():
        os.close(handle)
    os.close(descriptor)
    if violations:
        raise RuntimeError("Source mutation or monitoring loss detected")
    print(json.dumps({"watch": "passed", "source_pinned_files": len(pinned), "events": events_seen}), flush=True)


if __name__ == "__main__":
    main()

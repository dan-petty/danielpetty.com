#!/usr/bin/env python3
"""Restore test of one K8up restic repository.

The CronJob `k8up-restore-test` runs this program once a month in the namespace of a K8up
Schedule. The program reads the repository that the Schedule writes, restores the newest snapshot
of each backup path into a scratch folder, compares the restored files with the file list of the
snapshot, reads the largest file, and checks the known records of the source. It exits 1 when any
check fails, so the Job fails, and Kubernetes then keeps the last successful time of the CronJob.

The program runs only the restic commands `snapshots`, `restore` and `ls`. It never runs `backup`,
`forget`, `prune` or `unlock`, so it changes no snapshot of the repository. Each command has
`--no-lock`, because the key of the test can only read the bucket, and restic stops when it cannot
write its lock. A prune does not wait for a test with no lock, so the time of the CronJob keeps the
test and the prune apart. Python standard library only.

Settings (environment variables):
  RESTIC                  restic binary (default /tools/restic)
  SCRATCH                 scratch folder (default /scratch); holds the restic cache and the
                          restored tree of one snapshot at a time
  MAX_SNAPSHOT_AGE_DAYS   a group of snapshots whose newest snapshot is older is skipped (default 8)
  KNOWN_RECORDS           a JSON list of records that must be readable in a restored snapshot:
    {"kind": "file", "path": "/a/b"}                     a file that is not empty
    {"kind": "sqlite", "path": "/x.db", "sql": "..."}    an SQLite database whose integrity check
                                                         says ok and whose query gives a number
                                                         of 1 or more in its first column
    {"kind": "zip-sqlite", "path": "/x.zip", "member": "db.sql", "members": ["app.ini"],
     "sql": "..."}                                       an archive that passes the zip test, holds
                                                         the listed members, and whose SQL member
                                                         loads into an SQLite database that gives
                                                         that number
  The restic repository itself comes from the variables of restic (RESTIC_REPOSITORY,
  RESTIC_PASSWORD and the S3 keys).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping

_READ_BYTES = 65536
_MAX_REPORTED = 10


class Failure(Exception):
    """A check of the restore test failed."""


def say(message: str) -> None:
    print(message, flush=True)


def _restic_command(settings: Mapping[str, str], *args: str) -> list[str]:
    return [settings["RESTIC"], *args, "--no-lock"]


def _run_restic(settings: Mapping[str, str], env: Mapping[str, str], *args: str) -> None:
    command = _restic_command(settings, *args)
    say("+ restic " + " ".join(args))
    code = subprocess.run(command, env=dict(env), check=False).returncode
    if code != 0:
        raise Failure(f"restic {args[0]} exited with status {code}")


def _list_snapshots(settings: Mapping[str, str], env: Mapping[str, str]) -> list[dict[str, Any]]:
    command = _restic_command(settings, "snapshots", "--latest", "1", "--json")
    say("+ restic snapshots --latest 1 --json")
    done = subprocess.run(command, env=dict(env), check=False, capture_output=True, text=True)
    if done.returncode != 0:
        sys.stderr.write(done.stderr)
        raise Failure(f"restic snapshots exited with status {done.returncode}")
    try:
        snapshots = json.loads(done.stdout)
    except json.JSONDecodeError as error:
        raise Failure(f"restic snapshots gave no JSON: {error}") from error
    if not isinstance(snapshots, list):
        raise Failure("restic snapshots gave no list")
    return snapshots


_TIME = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})$"
)


def _snapshot_time(snapshot: Mapping[str, Any]) -> datetime:
    """The time of a snapshot. restic writes RFC 3339 with nanoseconds, which older versions of
    `datetime.fromisoformat` do not read."""
    match = _TIME.match(snapshot["time"])
    if match is None:
        raise Failure(f"snapshot {snapshot['id'][:8]} has the time {snapshot['time']!r}, which is no RFC 3339 time")
    year, month, day, hour, minute, second = (int(match.group(i)) for i in range(1, 7))
    micro = int((match.group(7) or "0")[:6].ljust(6, "0"))
    zone = match.group(8)
    if zone == "Z":
        offset = timezone.utc
    else:
        sign = 1 if zone[0] == "+" else -1
        offset = timezone(sign * timedelta(hours=int(zone[1:3]), minutes=int(zone[4:6])))
    return datetime(year, month, day, hour, minute, second, micro, tzinfo=offset)


def _listed_files(settings: Mapping[str, str], env: Mapping[str, str], snapshot_id: str) -> dict[str, int]:
    """The regular files of a snapshot, with their sizes, from `restic ls --json`."""
    command = _restic_command(settings, "ls", "--json", snapshot_id)
    say(f"+ restic ls --json {snapshot_id}")
    files: dict[str, int] = {}
    with subprocess.Popen(command, env=dict(env), stdout=subprocess.PIPE, text=True) as process:
        assert process.stdout is not None
        for line in process.stdout:
            node = json.loads(line)
            if node.get("type") == "file" and "path" in node:
                files[node["path"]] = int(node.get("size") or 0)
    if process.returncode != 0:
        raise Failure(f"restic ls exited with status {process.returncode}")
    return files


def _restored_files(root: Path) -> dict[str, int]:
    """The regular files below `root`, as paths from `root`, with their sizes."""
    files: dict[str, int] = {}
    for folder, _directories, names in os.walk(root, followlinks=False):
        for name in names:
            path = Path(folder) / name
            info = path.lstat()
            if stat.S_ISREG(info.st_mode):
                files["/" + path.relative_to(root).as_posix()] = info.st_size
    return files


def _compare(listed: Mapping[str, int], restored: Mapping[str, int]) -> list[str]:
    problems: list[str] = []
    missing = sorted(set(listed) - set(restored))
    extra = sorted(set(restored) - set(listed))
    other = sorted(p for p in set(listed) & set(restored) if listed[p] != restored[p])
    for label, paths in (("missing from the restore", missing), ("not in the snapshot", extra)):
        for path in paths[:_MAX_REPORTED]:
            problems.append(f"{path}: {label}")
        if len(paths) > _MAX_REPORTED:
            problems.append(f"... and {len(paths) - _MAX_REPORTED} more files {label}")
    for path in other[:_MAX_REPORTED]:
        problems.append(f"{path}: size {restored[path]} after the restore, {listed[path]} in the snapshot")
    return problems


def _read_largest(root: Path, files: Mapping[str, int]) -> str:
    """Read the start and the end of the largest file. Returns its path."""
    path = max(files, key=lambda name: files[name])
    size = files[path]
    with open(root / path.lstrip("/"), "rb") as handle:
        handle.read(_READ_BYTES)
        if size > _READ_BYTES:
            handle.seek(max(0, size - _READ_BYTES))
            handle.read(_READ_BYTES)
    return path


def _remove_tree(root: Path) -> None:
    """Delete a restored tree. restic restores the modes of the snapshot, and a folder with no
    write bit would keep its files."""
    for folder, _directories, _names in os.walk(root):
        os.chmod(folder, 0o700)
    shutil.rmtree(root, ignore_errors=True)


def _number(connection: sqlite3.Connection, sql: str) -> int:
    row = connection.execute(sql).fetchone()
    if row is None or not isinstance(row[0], int):
        raise Failure(f"the query gave no number: {sql}")
    return row[0]


def _check_record(record: Mapping[str, Any], root: Path) -> bool:
    """Check a known record in a restored tree. False when the tree does not hold its path."""
    kind, path = record["kind"], record["path"]
    target = root / path.lstrip("/")
    if not target.is_file():
        return False
    if target.stat().st_size == 0:
        raise Failure(f"known record {path} is an empty file")
    minimum = int(record.get("min", 1))
    if kind == "file":
        with open(target, "rb") as handle:
            handle.read(1)
    elif kind == "sqlite":
        connection = sqlite3.connect(f"file:{target}?mode=ro&immutable=1", uri=True)
        try:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                raise Failure(f"known record {path}: the integrity check says {integrity}")
            count = _number(connection, record["sql"])
        except sqlite3.Error as error:
            raise Failure(f"known record {path}: {error}") from error
        finally:
            connection.close()
        if count < minimum:
            raise Failure(f"known record {path}: the query gave {count}, below {minimum}")
    elif kind == "zip-sqlite":
        try:
            with zipfile.ZipFile(target) as archive:
                bad = archive.testzip()
                if bad is not None:
                    raise Failure(f"known record {path}: the archive member {bad} fails its check")
                names = set(archive.namelist())
                for member in [record["member"], *record.get("members", [])]:
                    if member not in names:
                        raise Failure(f"known record {path}: the archive has no member {member}")
                script = archive.read(record["member"]).decode("utf-8")
        except zipfile.BadZipFile as error:
            raise Failure(f"known record {path}: {error}") from error
        connection = sqlite3.connect(":memory:")
        try:
            connection.executescript(script)
            count = _number(connection, record["sql"])
        except sqlite3.Error as error:
            raise Failure(f"known record {path}: {error}") from error
        finally:
            connection.close()
        if count < minimum:
            raise Failure(f"known record {path}: the query gave {count}, below {minimum}")
    else:
        raise Failure(f"known record {path}: unknown kind {kind}")
    return True


def _parse_records(text: str) -> list[dict[str, Any]]:
    try:
        records = json.loads(text)
    except json.JSONDecodeError as error:
        raise Failure(f"KNOWN_RECORDS is no JSON: {error}") from error
    if not isinstance(records, list):
        raise Failure("KNOWN_RECORDS is no list")
    for record in records:
        if not isinstance(record, dict) or "kind" not in record or "path" not in record:
            raise Failure(f"KNOWN_RECORDS holds an entry with no kind or path: {record}")
        if record["kind"] not in {"file", "sqlite", "zip-sqlite"}:
            raise Failure(f"KNOWN_RECORDS holds an unknown kind: {record['kind']}")
    return records


def run(settings: Mapping[str, str], env: Mapping[str, str], now: datetime) -> None:
    records = _parse_records(settings["KNOWN_RECORDS"])
    scratch = Path(settings["SCRATCH"])
    restore_root = scratch / "restore"
    restore_root.mkdir(parents=True, exist_ok=True)
    (scratch / "cache").mkdir(exist_ok=True)

    limit = timedelta(days=float(settings["MAX_SNAPSHOT_AGE_DAYS"]))
    snapshots = _list_snapshots(settings, env)
    if not snapshots:
        raise Failure("the repository holds no snapshot")
    young = []
    for snapshot in snapshots:
        age = now - _snapshot_time(snapshot)
        label = f"{snapshot['id'][:8]} {snapshot['time']} {snapshot['paths']}"
        if age > limit:
            say(f"skip snapshot {label}: older than {settings['MAX_SNAPSHOT_AGE_DAYS']} days")
        else:
            young.append(snapshot)
    if not young:
        raise Failure(f"no snapshot younger than {settings['MAX_SNAPSHOT_AGE_DAYS']} days")

    pending = list(records)
    problems: list[str] = []
    total_files = total_bytes = 0
    for snapshot in young:
        snapshot_id = snapshot["id"]
        label = f"{snapshot_id[:8]} {snapshot['time']} {snapshot['paths']}"
        target = restore_root / snapshot_id
        say(f"snapshot {label}")
        try:
            _run_restic(settings, env, "restore", snapshot_id, "--target", str(target), "--verify")
            listed = _listed_files(settings, env, snapshot_id)
            restored = _restored_files(target)
            if not listed:
                problems.append(f"snapshot {snapshot_id[:8]} lists no file")
                continue
            found = _compare(listed, restored)
            if found:
                problems.extend(f"snapshot {snapshot_id[:8]}: {line}" for line in found)
                continue
            largest = _read_largest(target, restored)
            say(f"restored {len(restored)} files, {sum(restored.values())} bytes; read {largest}")
            total_files += len(restored)
            total_bytes += sum(restored.values())
            for record in list(pending):
                try:
                    if _check_record(record, target):
                        say(f"known record {record['path']} ({record['kind']}): ok")
                        pending.remove(record)
                except Failure as error:
                    problems.append(f"snapshot {snapshot_id[:8]}: {error}")
                    pending.remove(record)
        finally:
            _remove_tree(target)
    for record in pending:
        problems.append(f"known record not found in any snapshot: {record['path']}")
    if problems:
        raise Failure("\n".join(problems))
    say(f"restore test passed: {len(young)} snapshots, {total_files} files, {total_bytes} bytes")


def main(argv: list[str] | None = None, environ: Mapping[str, str] | None = None) -> int:
    env = dict(os.environ if environ is None else environ)
    settings = {
        "RESTIC": env.get("RESTIC", "/tools/restic"),
        "SCRATCH": env.get("SCRATCH", "/scratch"),
        "MAX_SNAPSHOT_AGE_DAYS": env.get("MAX_SNAPSHOT_AGE_DAYS", "8"),
        "KNOWN_RECORDS": env.get("KNOWN_RECORDS", "[]"),
    }
    env.setdefault("RESTIC_CACHE_DIR", str(Path(settings["SCRATCH"]) / "cache"))
    env.setdefault("TMPDIR", str(Path(settings["SCRATCH"]) / "tmp"))
    Path(env["TMPDIR"]).mkdir(parents=True, exist_ok=True)
    try:
        run(settings, env, datetime.now(timezone.utc))
    except (Failure, OSError, ValueError, KeyError) as error:
        print(f"restore test FAILED:\n{error}", file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

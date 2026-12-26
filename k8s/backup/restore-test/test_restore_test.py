"""Offline unit tests of the restore test programs of k8s/backup/restore-test/.

The volume program runs restic, so the tests give it a fake `restic` executable that copies a
prepared tree. One case runs the real restic when the variable RESTIC_BIN names its binary (the
restic of the K8up image). The database program calls the Kubernetes API, so the tests give it a
fake API server on the loopback interface. The tests need no cluster and no network.

    python3 -m unittest scripts/test_restore_test.py
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True  # the programs are the files of a ConfigMap folder: leave no cache there

_PROGRAMS = Path(__file__).resolve().parent


def _load(name: str, filename: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, _PROGRAMS / filename)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The fake restic is a Python script. FAKE_RESTIC names a folder with `snapshots.json`, one tree
# for each snapshot in `trees/<id>/`, and one listing for each snapshot in `listings/<id>.json`.
# Each call is appended to `calls.log`. The key of a restore test can write no lock, so a call with no
# `--no-lock` fails as the real restic does with that key.
FAKE_RESTIC = """#!/usr/bin/env python3
import json, os, shutil, sys
base = os.environ["FAKE_RESTIC"]
with open(os.path.join(base, "calls.log"), "a") as log:
    log.write(" ".join(sys.argv[1:]) + "\\n")
command = sys.argv[1]
if "--no-lock" not in sys.argv:
    sys.exit("unable to create lock in backend: client.PutObject: Access Denied.")
if command == "snapshots":
    with open(os.path.join(base, "snapshots.json")) as handle:
        sys.stdout.write(handle.read())
elif command == "restore":
    snapshot = sys.argv[2]
    target = sys.argv[sys.argv.index("--target") + 1]
    source = os.path.join(base, "trees", snapshot)
    if not os.path.isdir(source):
        sys.exit("fake restic: no tree for snapshot " + snapshot)
    shutil.copytree(source, target, dirs_exist_ok=True)
elif command == "ls":
    snapshot = sys.argv[sys.argv.index("--json") + 1]
    with open(os.path.join(base, "listings", snapshot + ".json")) as handle:
        sys.stdout.write(handle.read())
else:
    sys.exit("fake restic: unexpected command " + command)
"""


class FakeRepository:
    """A folder that the fake restic reads."""

    def __init__(self, base: Path) -> None:
        self.base = base
        (base / "trees").mkdir(parents=True)
        (base / "listings").mkdir()
        self.snapshots: list[dict[str, Any]] = []
        self.restic = base / "restic"
        self.restic.write_text(FAKE_RESTIC)
        self.restic.chmod(0o755)

    def add(
        self,
        snapshot: str,
        paths: list[str],
        files: dict[str, bytes],
        age_days: float = 1.0,
        restored: dict[str, bytes] | None = None,
        listed: dict[str, int] | None = None,
    ) -> None:
        """Add a snapshot. `files` is the content of the snapshot, `restored` what the restore
        writes when it differs, and `listed` the sizes that the file list gives when they differ."""
        when = datetime.now(timezone.utc) - timedelta(days=age_days)
        self.snapshots.append(
            {
                "time": when.strftime("%Y-%m-%dT%H:%M:%S.123456789Z"),
                "paths": paths,
                "hostname": "test",
                "id": snapshot,
                "short_id": snapshot[:8],
            }
        )
        tree = self.base / "trees" / snapshot
        tree.mkdir(parents=True, exist_ok=True)
        for path, content in (files if restored is None else restored).items():
            target = tree / path.lstrip("/")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        sizes = listed if listed is not None else {path: len(data) for path, data in files.items()}
        nodes = [{"struct_type": "snapshot", "id": snapshot}]
        for path, size in sizes.items():
            nodes.append({"struct_type": "node", "path": path, "type": "file", "size": size})
        nodes.append({"struct_type": "node", "path": "/some-dir", "type": "dir"})
        nodes.append({"struct_type": "node", "path": "/some-link", "type": "symlink"})
        (self.base / "listings" / f"{snapshot}.json").write_text(
            "".join(json.dumps(node) + "\n" for node in nodes)
        )
        (self.base / "snapshots.json").write_text(json.dumps(self.snapshots))

    def calls(self) -> list[str]:
        log = self.base / "calls.log"
        return log.read_text().splitlines() if log.exists() else []


def sqlite_bytes(statements: list[str]) -> bytes:
    """A SQLite database file with the statements run in it."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "x.db"
        connection = sqlite3.connect(path)
        for statement in statements:
            connection.execute(statement)
        connection.commit()
        connection.close()
        return path.read_bytes()


def zip_bytes(members: dict[str, str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in members.items():
            archive.writestr(name, text)
    return buffer.getvalue()


class VolumeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.volume = _load("restore_volume", "restore-volume.py")

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.repo = FakeRepository(self.tmp / "fake")
        self.scratch = self.tmp / "scratch"

    def run_program(self, records: list[dict[str, Any]] | None = None, **extra: str) -> tuple[int, str]:
        env = {
            "RESTIC": str(self.repo.restic),
            "FAKE_RESTIC": str(self.repo.base),
            "SCRATCH": str(self.scratch),
            "KNOWN_RECORDS": json.dumps(records or []),
            "PATH": os.environ["PATH"],
        }
        env.update(extra)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.volume.main([], env)
        return code, out.getvalue() + err.getvalue()

    def test_restore_of_a_young_snapshot_passes(self) -> None:
        self.repo.add("aaaa1111", ["/data/claim"], {"/data/claim/a.txt": b"one", "/data/claim/b/c.bin": b"two2"})
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        self.assertIn("restore test passed", output)
        self.assertIn("aaaa1111", output)

    def test_only_snapshots_restore_and_ls_run(self) -> None:
        self.repo.add("aaaa1111", ["/data/claim"], {"/data/claim/a.txt": b"one"})
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        commands = {line.split()[0] for line in self.repo.calls()}
        self.assertEqual(commands, {"snapshots", "restore", "ls"})
        restore = next(line for line in self.repo.calls() if line.startswith("restore"))
        self.assertIn("--verify", restore)

    def test_each_restic_command_writes_no_lock(self) -> None:
        self.repo.add("aaaa1111", ["/data/claim"], {"/data/claim/a.txt": b"one"})
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        for call in self.repo.calls():
            self.assertIn("--no-lock", call.split())
            self.assertNotIn("--retry-lock", call.split())

    def test_the_time_of_a_snapshot_is_read_with_nanoseconds_and_with_an_offset(self) -> None:
        read = self.volume._snapshot_time
        self.assertEqual(
            read({"id": "x", "time": "2026-12-16T04:26:07.55052978Z"}),
            datetime(2026, 12, 16, 4, 26, 7, 550529, tzinfo=timezone.utc),
        )
        self.assertEqual(
            read({"id": "x", "time": "2026-12-16T05:26:07+01:00"}),
            datetime(2026, 12, 16, 4, 26, 7, tzinfo=timezone.utc),
        )
        with self.assertRaises(self.volume.Failure):
            read({"id": "x", "time": "yesterday"})

    def test_snapshot_older_than_the_limit_is_skipped(self) -> None:
        self.repo.add("aaaa1111", ["/data/claim"], {"/data/claim/a.txt": b"one"})
        self.repo.add("bbbb2222", ["/data/gone"], {"/data/gone/z.txt": b"z"}, age_days=40)
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        restores = [line for line in self.repo.calls() if line.startswith("restore")]
        self.assertEqual(len(restores), 1)
        self.assertIn("aaaa1111", restores[0])
        self.assertIn("bbbb2222", output)

    def test_no_young_snapshot_fails(self) -> None:
        self.repo.add("aaaa1111", ["/data/claim"], {"/data/claim/a.txt": b"one"}, age_days=9)
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("no snapshot younger than 8 days", output)

    def test_an_empty_repository_fails(self) -> None:
        (self.repo.base / "snapshots.json").write_text("[]")
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("no snapshot", output)

    def test_a_missing_restored_file_fails_and_names_it(self) -> None:
        files = {"/data/claim/a.txt": b"one", "/data/claim/b.txt": b"two"}
        self.repo.add("aaaa1111", ["/data/claim"], files, restored={"/data/claim/a.txt": b"one"})
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("/data/claim/b.txt", output)
        self.assertIn("missing", output)

    def test_a_file_of_another_size_fails_and_names_it(self) -> None:
        files = {"/data/claim/a.txt": b"one"}
        self.repo.add("aaaa1111", ["/data/claim"], files, restored={"/data/claim/a.txt": b"one!"})
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("/data/claim/a.txt", output)
        self.assertIn("size", output)

    def test_an_extra_restored_file_fails(self) -> None:
        files = {"/data/claim/a.txt": b"one"}
        self.repo.add(
            "aaaa1111",
            ["/data/claim"],
            files,
            restored={"/data/claim/a.txt": b"one", "/data/claim/extra.txt": b"x"},
        )
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("/data/claim/extra.txt", output)

    def test_a_snapshot_with_no_file_fails(self) -> None:
        self.repo.add("aaaa1111", ["/data/claim"], {})
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("no file", output)

    def test_file_record_passes_and_fails(self) -> None:
        self.repo.add("aaaa1111", ["/data/claim"], {"/data/claim/a.txt": b"one"})
        code, output = self.run_program([{"kind": "file", "path": "/data/claim/a.txt"}])
        self.assertEqual(code, 0, output)
        code, output = self.run_program([{"kind": "file", "path": "/data/claim/absent.txt"}])
        self.assertEqual(code, 1)
        self.assertIn("/data/claim/absent.txt", output)

    def test_a_record_with_an_empty_file_fails(self) -> None:
        self.repo.add("aaaa1111", ["/data/claim"], {"/data/claim/a.txt": b"one", "/e": b""})
        code, output = self.run_program([{"kind": "file", "path": "/e"}])
        self.assertEqual(code, 1)
        self.assertIn("/e", output)

    def test_sqlite_record(self) -> None:
        good = sqlite_bytes(["create table user (id integer)", "insert into user values (1)"])
        empty = sqlite_bytes(["create table user (id integer)"])
        self.repo.add("aaaa1111", ["/llm-open-webui.db"], {"/llm-open-webui.db": good})
        self.repo.add("bbbb2222", ["/empty.db"], {"/empty.db": empty})
        record = {"kind": "sqlite", "path": "/llm-open-webui.db", "sql": "SELECT count(*) FROM user"}
        code, output = self.run_program([record])
        self.assertEqual(code, 0, output)
        code, output = self.run_program([{**record, "path": "/empty.db"}])
        self.assertEqual(code, 1)
        self.assertIn("/empty.db", output)
        self.assertIn("0", output)

    def test_sqlite_record_with_a_bad_database_fails(self) -> None:
        self.repo.add("aaaa1111", ["/x.db"], {"/x.db": b"this is not a database" * 100})
        record = {"kind": "sqlite", "path": "/x.db", "sql": "SELECT 1"}
        code, output = self.run_program([record])
        self.assertEqual(code, 1)
        self.assertIn("/x.db", output)

    def test_zip_sqlite_record(self) -> None:
        sql = 'CREATE TABLE "user" (id integer); INSERT INTO "user" VALUES (1);'
        good = zip_bytes({"gitea-db.sql": sql, "app.ini": "[server]"})
        no_row = zip_bytes({"gitea-db.sql": 'CREATE TABLE "user" (id integer);', "app.ini": "x"})
        no_ini = zip_bytes({"gitea-db.sql": sql})
        self.repo.add("aaaa1111", ["/gitea-gitea.zip"], {"/gitea-gitea.zip": good})
        record = {
            "kind": "zip-sqlite",
            "path": "/gitea-gitea.zip",
            "member": "gitea-db.sql",
            "members": ["app.ini"],
            "sql": 'SELECT count(*) FROM "user"',
        }
        code, output = self.run_program([record])
        self.assertEqual(code, 0, output)
        for name, content in (("no_row", no_row), ("no_ini", no_ini)):
            self.setUp()
            self.repo.add("aaaa1111", ["/gitea-gitea.zip"], {"/gitea-gitea.zip": content})
            code, output = self.run_program([record])
            self.assertEqual(code, 1, name)
            self.assertIn("/gitea-gitea.zip", output)

    def test_a_record_that_no_snapshot_holds_fails(self) -> None:
        self.repo.add("aaaa1111", ["/data/a"], {"/data/a/x": b"1"})
        self.repo.add("bbbb2222", ["/data/b"], {"/data/b/y": b"1"})
        code, output = self.run_program([{"kind": "file", "path": "/data/c/z"}])
        self.assertEqual(code, 1)
        self.assertIn("known record not found", output)
        self.assertIn("/data/c/z", output)

    def test_a_record_of_the_second_snapshot_is_found(self) -> None:
        self.repo.add("aaaa1111", ["/data/a"], {"/data/a/x": b"1"})
        self.repo.add("bbbb2222", ["/data/b"], {"/data/b/y": b"1"})
        code, output = self.run_program([{"kind": "file", "path": "/data/b/y"}])
        self.assertEqual(code, 0, output)

    def test_invalid_records_fail(self) -> None:
        self.repo.add("aaaa1111", ["/data/a"], {"/data/a/x": b"1"})
        code, output = self.run_program(None, KNOWN_RECORDS="not json")
        self.assertEqual(code, 1)
        self.assertIn("KNOWN_RECORDS", output)
        code, output = self.run_program([{"kind": "unknown", "path": "/data/a/x"}])
        self.assertEqual(code, 1)
        self.assertIn("unknown", output)

    def test_a_failed_restic_command_fails(self) -> None:
        self.repo.add("aaaa1111", ["/data/a"], {"/data/a/x": b"1"})
        (self.repo.base / "trees" / "aaaa1111").rename(self.repo.base / "trees" / "moved")
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("restic restore", output)

    def test_each_restored_tree_is_deleted_after_its_check(self) -> None:
        self.repo.add("aaaa1111", ["/data/a"], {"/data/a/x": b"1"})
        self.repo.add("bbbb2222", ["/data/b"], {"/data/b/y": b"1"})
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        restored = self.scratch / "restore"
        self.assertEqual(list(restored.iterdir()) if restored.exists() else [], [])


CLUSTERS = "/apis/postgresql.cnpg.io/v1/namespaces/llm/clusters"
PODS = "/api/v1/namespaces/llm/pods"
CLAIMS = "/api/v1/namespaces/llm/persistentvolumeclaims"


class FakeKube:
    """A Kubernetes API server on the loopback interface, with the few calls of the program."""

    def __init__(self) -> None:
        self.requests: list[tuple[str, str]] = []
        self.created: dict[str, dict[str, Any]] = {}
        self.clusters: dict[str, dict[str, Any]] = {}
        self.pods: dict[str, dict[str, Any]] = {}
        self.cluster_ready_after = 1  # GET calls of the Cluster before it is Ready; None: never
        self.pod_end_after = 1  # GET calls of the pod before it ends
        self.pod_end_phase = "Succeeded"
        self.pod_log = "known row query gave 3\n"
        self.claims_stay = False
        self.sources = {
            "llm-gateway-db": {
                "metadata": {"name": "llm-gateway-db"},
                "spec": {"imageName": "ghcr.io/cloudnative-pg/postgresql:18.6@sha256:aaaa"},
            }
        }
        self.reads: dict[str, int] = {}
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args: Any) -> None:
                return

            def _send(self, code: int, body: Any, text: bool = False) -> None:
                data = body.encode() if text else json.dumps(body).encode()
                self.send_response(code)
                self.send_header("Content-Type", "text/plain" if text else "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def _body(self) -> dict[str, Any]:
                length = int(self.headers.get("Content-Length") or 0)
                return json.loads(self.rfile.read(length)) if length else {}

            def do_POST(self) -> None:
                fake.requests.append(("POST", self.path))
                body = self._body()
                name = body["metadata"]["name"]
                store = fake.clusters if self.path == CLUSTERS else fake.pods
                if name in store:
                    return self._send(409, {"reason": "AlreadyExists"})
                store[name] = body
                fake.created[name] = body
                self._send(201, body)

            def do_DELETE(self) -> None:
                fake.requests.append(("DELETE", self.path))
                name = self.path.rsplit("/", 1)[1]
                store = fake.clusters if self.path.startswith(CLUSTERS) else fake.pods
                if name not in store:
                    return self._send(404, {"reason": "NotFound"})
                del store[name]
                self._send(200, {"status": "Success"})

            def do_GET(self) -> None:
                fake.requests.append(("GET", self.path))
                path = self.path.split("?")[0]
                if path == CLAIMS:
                    stay = fake.claims_stay or bool(fake.clusters)
                    items = [{"metadata": {"name": "scratch-1"}}] if stay else []
                    return self._send(200, {"items": items})
                name = path.rsplit("/", 1)[1]
                if path.endswith("/log"):
                    return self._send(200, fake.pod_log, text=True)
                if path.startswith(CLUSTERS):
                    if name in fake.sources:
                        return self._send(200, fake.sources[name])
                    if name not in fake.clusters:
                        return self._send(404, {"reason": "NotFound"})
                    fake.reads[name] = fake.reads.get(name, 0) + 1
                    ready = (
                        fake.cluster_ready_after is not None
                        and fake.reads[name] > fake.cluster_ready_after
                    )
                    status = {"conditions": [{"type": "Ready", "status": "True" if ready else "False"}]}
                    return self._send(200, {**fake.clusters[name], "status": status})
                if path.startswith(PODS):
                    if name not in fake.pods:
                        return self._send(404, {"reason": "NotFound"})
                    fake.reads[name] = fake.reads.get(name, 0) + 1
                    ended = fake.reads[name] > fake.pod_end_after
                    phase = fake.pod_end_phase if ended else "Pending"
                    return self._send(200, {**fake.pods[name], "status": {"phase": phase}})
                self._send(404, {"reason": "NotFound"})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def count(self, method: str, prefix: str) -> int:
        return sum(1 for m, path in self.requests if m == method and path.startswith(prefix))


TEMPLATE = {
    "apiVersion": "postgresql.cnpg.io/v1",
    "kind": "Cluster",
    "metadata": {"name": "llm-gateway-db-restore", "labels": {"app.kubernetes.io/component": "restore-test"}},
    "spec": {
        "instances": 1,
        "enableSuperuserAccess": True,
        "storage": {"storageClass": "local-path", "size": "5Gi"},
        "bootstrap": {"recovery": {"source": "source", "database": "litellm", "owner": "litellm"}},
        "externalClusters": [
            {
                "name": "source",
                "plugin": {
                    "name": "barman-cloud.cloudnative-pg.io",
                    "parameters": {"barmanObjectName": "llm-gateway-db", "serverName": "llm-gateway-db"},
                },
            }
        ],
    },
}


class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.database = _load("restore_database", "restore-database.py")

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.kube = FakeKube()
        self.addCleanup(self.kube.close)
        self.template = json.loads(json.dumps(TEMPLATE))

    def run_program(self, **extra: str) -> tuple[int, str]:
        template = self.tmp / "cluster.json"
        template.write_text(json.dumps(self.template))
        env = {
            "KUBERNETES_API": self.kube.url,
            "TOKEN_FILE": str(self.tmp / "no-token"),
            "NAMESPACE": "llm",
            "SOURCE_CLUSTER": "llm-gateway-db",
            "TEMPLATE": str(template),
            "CHECK_SQL": 'SELECT count(*) FROM "LiteLLM_VerificationToken"',
            "CHECK_DATABASE": "litellm",
            "POD_NAME": "llm-gateway-db-restore-test-abc-xyz",
            "POD_UID": "0000-1111",
            "POLL_SECONDS": "0.01",
            "CLUSTER_TIMEOUT": "5",
            "CHECK_TIMEOUT": "5",
            "CLEANUP_TIMEOUT": "1",
        }
        env.update(extra)
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.database.main([], env)
        return code, out.getvalue() + err.getvalue()

    def test_a_restore_that_passes_cleans_up(self) -> None:
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        self.assertIn("known row query gave 3", output)
        self.assertIn("restore test passed", output)
        self.assertEqual(self.kube.count("POST", CLUSTERS), 1)
        self.assertEqual(self.kube.count("POST", PODS), 1)
        self.assertEqual(self.kube.count("DELETE", PODS + "/llm-gateway-db-restore-check"), 1)
        self.assertEqual(self.kube.count("DELETE", CLUSTERS + "/llm-gateway-db-restore"), 1)
        self.assertEqual(self.kube.clusters, {})
        self.assertEqual(self.kube.pods, {})

    def run_check_script(self, refused: int) -> subprocess.CompletedProcess[str]:
        """Run the script of the check pod with a database that refuses the first `refused` calls."""
        cfg = {
            "namespace": "llm",
            "owner": {},
            "database": "litellm",
            "sql": "SELECT 1",
            "minimum": 1,
            "check_timeout": 60,
        }
        pod = self.database._check_pod("check", "scratch", "image", cfg)
        script = pod["spec"]["containers"][0]["command"][2]
        left = self.tmp / "refused"
        left.write_text(str(refused))
        refuse = (
            "#!/bin/sh\n"
            f'n=$(cat "{left}")\n'
            f'if [ "$n" -gt 0 ]; then echo $((n - 1)) >"{left}"; echo "Connection refused" >&2; exit 2; fi\n'
        )
        for name, answer in (("pg_isready", ""), ("psql", "echo 3\n"), ("sleep", "")):
            fake = self.tmp / name
            fake.write_text(("#!/bin/sh\n" if name == "sleep" else refuse) + answer)
            fake.chmod(0o755)
        env = {"PATH": f"{self.tmp}:{os.environ['PATH']}", "CHECK_SQL": "SELECT 1", "CHECK_MIN": "1"}
        return subprocess.run(["sh", "-c", script], env=env, capture_output=True, text=True, timeout=60)

    def test_the_check_waits_for_a_database_that_refuses_a_new_pod(self) -> None:
        result = self.run_check_script(refused=3)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("known row query gave 3", result.stdout)

    def test_the_check_stops_when_the_database_never_answers(self) -> None:
        result = self.run_check_script(refused=1000)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("known row query gave", result.stdout)
        self.assertIn("Connection refused", result.stderr)
        # 60 tries and then the query: 61 of the 1000 refusals are used.
        self.assertEqual((self.tmp / "refused").read_text().strip(), "939")

    def test_the_program_prints_the_assertion_of_the_plugin_list(self) -> None:
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        self.assertIn("scratch Cluster llm-gateway-db-restore sets no plugin with isWALArchiver: true", output)

    def test_the_cluster_is_owned_by_the_pod_and_has_no_plugins(self) -> None:
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        cluster = self.kube.created["llm-gateway-db-restore"]
        self.assertEqual(cluster["metadata"]["namespace"], "llm")
        owner = cluster["metadata"]["ownerReferences"][0]
        self.assertEqual((owner["kind"], owner["name"], owner["uid"]), ("Pod", "llm-gateway-db-restore-test-abc-xyz", "0000-1111"))
        self.assertNotIn("plugins", cluster["spec"])
        self.assertIn("recovery", cluster["spec"]["bootstrap"])

    def test_a_wal_archiver_in_the_template_is_refused_before_any_call(self) -> None:
        self.template["spec"]["plugins"] = [
            {"name": "barman-cloud.cloudnative-pg.io", "isWALArchiver": True, "parameters": {"barmanObjectName": "x"}}
        ]
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("isWALArchiver", output)
        self.assertEqual(self.kube.requests, [])

    def test_a_wal_archiver_on_an_external_cluster_is_refused_before_any_call(self) -> None:
        self.template["spec"]["externalClusters"][0]["plugin"]["isWALArchiver"] = True
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("isWALArchiver", output)
        self.assertEqual(self.kube.requests, [])

    def test_a_plugin_that_archives_nothing_is_allowed(self) -> None:
        self.template["spec"]["plugins"] = [{"name": "other.example.com", "isWALArchiver": False}]
        code, output = self.run_program()
        self.assertEqual(code, 0, output)

    def test_the_live_cluster_is_never_touched(self) -> None:
        self.template["metadata"]["name"] = "llm-gateway-db"
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("llm-gateway-db", output)
        self.assertEqual(self.kube.requests, [])

    def test_the_live_cluster_is_only_read(self) -> None:
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        for method, path in self.kube.requests:
            if path.endswith("/clusters/llm-gateway-db"):
                self.assertEqual(method, "GET", path)

    def test_the_scratch_cluster_and_the_check_pod_use_the_image_of_the_source(self) -> None:
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        image = "ghcr.io/cloudnative-pg/postgresql:18.6@sha256:aaaa"
        self.assertEqual(self.kube.created["llm-gateway-db-restore"]["spec"]["imageName"], image)
        self.assertEqual(self.kube.created["llm-gateway-db-restore-check"]["spec"]["containers"][0]["image"], image)

    def test_a_source_with_no_image_name_fails_before_any_change(self) -> None:
        self.kube.sources["llm-gateway-db"]["spec"] = {}
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("imageName", output)
        self.assertEqual(self.kube.count("POST", CLUSTERS), 0)

    def test_a_template_with_no_recovery_is_refused(self) -> None:
        del self.template["spec"]["bootstrap"]["recovery"]
        self.template["spec"]["bootstrap"]["initdb"] = {"database": "x"}
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("recovery", output)
        self.assertEqual(self.kube.requests, [])

    def test_a_leftover_scratch_cluster_is_deleted_first(self) -> None:
        self.kube.clusters["llm-gateway-db-restore"] = {"metadata": {"name": "llm-gateway-db-restore"}}
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        order = [(m, p) for m, p in self.kube.requests if m in {"DELETE", "POST"} and "/clusters" in p]
        self.assertEqual(order[0][0], "DELETE")
        self.assertEqual(order[1][0], "POST")

    def test_the_check_pod_runs_restricted_and_reads_the_superuser_secret(self) -> None:
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        pod = self.kube.created["llm-gateway-db-restore-check"]
        spec = pod["spec"]
        self.assertFalse(spec["automountServiceAccountToken"])
        self.assertEqual(spec["restartPolicy"], "Never")
        self.assertTrue(spec["securityContext"]["runAsNonRoot"])
        container = spec["containers"][0]
        self.assertEqual(container["image"], "ghcr.io/cloudnative-pg/postgresql:18.6@sha256:aaaa")
        self.assertFalse(container["securityContext"]["allowPrivilegeEscalation"])
        self.assertTrue(container["securityContext"]["readOnlyRootFilesystem"])
        self.assertEqual(container["securityContext"]["capabilities"]["drop"], ["ALL"])
        env = {item["name"]: item for item in container["env"]}
        self.assertEqual(env["PGHOST"]["value"], "llm-gateway-db-restore-rw")
        self.assertEqual(env["PGDATABASE"]["value"], "litellm")
        self.assertEqual(env["PGPASSWORD"]["valueFrom"]["secretKeyRef"]["name"], "llm-gateway-db-restore-superuser")
        self.assertEqual(env["PGUSER"]["valueFrom"]["secretKeyRef"]["name"], "llm-gateway-db-restore-superuser")
        self.assertEqual(pod["metadata"]["labels"]["app.kubernetes.io/component"], "restore-test-check")
        self.assertEqual(pod["metadata"]["ownerReferences"][0]["uid"], "0000-1111")

    def test_a_failed_check_pod_fails_after_the_cleanup(self) -> None:
        self.kube.pod_end_phase = "Failed"
        self.kube.pod_log = "known row query gave 0\n"
        code, output = self.run_program()
        self.assertEqual(code, 1)
        self.assertIn("known row query gave 0", output)
        self.assertEqual(self.kube.clusters, {})
        self.assertEqual(self.kube.pods, {})

    def test_a_cluster_that_is_never_ready_fails_after_the_cleanup(self) -> None:
        self.kube.cluster_ready_after = None
        code, output = self.run_program(CLUSTER_TIMEOUT="0.3")
        self.assertEqual(code, 1)
        self.assertIn("not Ready", output)
        self.assertEqual(self.kube.count("POST", PODS), 0)
        self.assertEqual(self.kube.clusters, {})

    def test_a_check_pod_that_never_ends_fails_after_the_cleanup(self) -> None:
        self.kube.pod_end_after = 10**9
        code, output = self.run_program(CHECK_TIMEOUT="0.3")
        self.assertEqual(code, 1)
        self.assertIn("did not end", output)
        self.assertEqual(self.kube.clusters, {})
        self.assertEqual(self.kube.pods, {})

    def test_a_claim_that_stays_fails_the_run(self) -> None:
        self.kube.claims_stay = True
        code, output = self.run_program(CLEANUP_TIMEOUT="0.3")
        self.assertEqual(code, 1)
        self.assertIn("claim", output)

    def test_the_program_calls_only_its_own_objects(self) -> None:
        code, output = self.run_program()
        self.assertEqual(code, 0, output)
        allowed = re.compile(
            r"^(/apis/postgresql\.cnpg\.io/v1/namespaces/llm/clusters(/llm-gateway-db-restore|/llm-gateway-db)?"
            r"|/api/v1/namespaces/llm/pods(/llm-gateway-db-restore-check(/log)?)?"
            r"|/api/v1/namespaces/llm/persistentvolumeclaims)$"
        )
        for method, path in self.kube.requests:
            self.assertRegex(path.split("?")[0], allowed, f"{method} {path}")


@unittest.skipUnless(os.environ.get("RESTIC_BIN"), "RESTIC_BIN names no restic binary")
class RealResticTests(unittest.TestCase):
    """The program against a real restic repository on the local disk."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.volume = _load("restore_volume_real", "restore-volume.py")

    def restic(self, *args: str, env: dict[str, str]) -> None:
        subprocess.run([os.environ["RESTIC_BIN"], *args], check=True, env=env, capture_output=True)

    def test_a_real_repository_restores_and_a_damaged_pack_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            data = base / "data"
            (data / "sub").mkdir(parents=True)
            (data / "a.txt").write_text("hello\n")
            (data / "sub" / "big.bin").write_bytes(os.urandom(300_000))
            (data / "link").symlink_to("a.txt")
            (base / "x.db").write_bytes(
                sqlite_bytes(["create table user (id integer)", "insert into user values (1)"])
            )
            env = {
                **os.environ,
                "RESTIC_REPOSITORY": str(base / "repo"),
                "RESTIC_PASSWORD": "test",
                "RESTIC_CACHE_DIR": str(base / "cache-backup"),
            }
            self.restic("init", env=env)
            self.restic("backup", "--host", "test", str(data), env=env)
            self.restic("backup", "--host", "test", str(base / "x.db"), env=env)
            run_env = {
                **env,
                "RESTIC": os.environ["RESTIC_BIN"],
                "SCRATCH": str(base / "scratch"),
                "KNOWN_RECORDS": json.dumps(
                    [{"kind": "sqlite", "path": str(base / "x.db"), "sql": "SELECT count(*) FROM user"}]
                ),
            }
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                code = self.volume.main([], run_env)
            self.assertEqual(code, 0, out.getvalue())
            self.assertIn("restore test passed", out.getvalue())

            packs = [p for p in (base / "repo" / "data").rglob("*") if p.is_file()]
            biggest = max(packs, key=lambda p: p.stat().st_size)
            biggest.chmod(0o600)
            content = bytearray(biggest.read_bytes())
            for offset in range(0, len(content), 4096):
                content[offset] ^= 0xFF
            biggest.write_bytes(bytes(content))
            run_env["SCRATCH"] = str(base / "scratch2")
            run_env["RESTIC_CACHE_DIR"] = str(base / "cache2")
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                code = self.volume.main([], run_env)
            self.assertEqual(code, 1, out.getvalue())


if __name__ == "__main__":
    sys.exit(unittest.main())

"""Tests of the backup command `python -m src.backup`, which K8up runs in the pod."""

import os
import sqlite3
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from src.db import SCHEMA

SERVICE_DIR = Path(__file__).resolve().parents[1]
INSERT = """
INSERT INTO activities
    (id, source, source_id, title, content, url, published_at, tags_json, media_json)
VALUES (?, 'note', ?, 'title', ?, 'https://example.com/', '2026-01-01T00:00:00Z', '[]', '[]')
"""


@pytest.fixture
def scratch(tmp_path: Path) -> Path:
    """Return the empty directory that the command gets as TMPDIR."""
    path = tmp_path / "tmp"
    path.mkdir()
    return path


def run_backup(db_path: Path, scratch: Path) -> subprocess.CompletedProcess[bytes]:
    env = os.environ | {"EVENT_DB_PATH": str(db_path), "TMPDIR": str(scratch)}
    return subprocess.run(
        [sys.executable, "-m", "src.backup"],
        cwd=SERVICE_DIR,
        env=env,
        capture_output=True,
        check=False,
        timeout=60,
    )


def add_row(db: sqlite3.Connection, number: int) -> None:
    db.execute(INSERT, (f"n{number}", f"n{number}", "x" * 2000))
    db.commit()


def test_copy_is_consistent_while_a_writer_adds_rows(tmp_path: Path, scratch: Path) -> None:
    db_path = tmp_path / "events.db"
    with sqlite3.connect(db_path) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
        for number in range(500):
            add_row(db, number)
    db.close()

    started, stop = threading.Event(), threading.Event()
    written = 500

    def write() -> None:
        nonlocal written
        writer = sqlite3.connect(db_path)
        # Without a checkpoint, the new rows are only in the WAL file.
        writer.execute("PRAGMA wal_autocheckpoint=0")
        while not stop.is_set():
            add_row(writer, written)
            written += 1
            if written == 600:
                started.set()
        writer.close()

    thread = threading.Thread(target=write)
    thread.start()
    try:
        assert started.wait(timeout=30)
        committed = written
        done = run_backup(db_path, scratch)
        after = written
    finally:
        stop.set()
        thread.join()

    assert done.returncode == 0, done.stderr.decode()
    assert after > committed, "the writer added no row during the copy"
    copy = tmp_path / "copy.db"
    copy.write_bytes(done.stdout)
    restored = sqlite3.connect(copy)
    assert restored.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    rows = {row[0] for row in restored.execute("SELECT id FROM activities")}
    restored.close()
    assert {f"n{number}" for number in range(committed)} <= rows
    assert list(scratch.iterdir()) == []


@pytest.mark.parametrize("content", [None, b"this file is not an SQLite database" * 100])
def test_an_error_gives_no_output(tmp_path: Path, scratch: Path, content: bytes | None) -> None:
    db_path = tmp_path / "events.db"
    if content is not None:
        db_path.write_bytes(content)

    done = run_backup(db_path, scratch)

    assert done.returncode != 0
    assert done.stdout == b""
    assert b"sqlite3." in done.stderr
    assert db_path.exists() == (content is not None)
    assert list(scratch.iterdir()) == []

"""Test that the image command stops with an open stream within the pod grace period."""

import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
from httpx_sse import connect_sse

SERVICE_DIR = Path(__file__).parents[1]
# The Deployment gives the pod 30 s from SIGTERM to SIGKILL.
STOP_LIMIT_SECONDS = 25


def _image_command() -> list[str]:
    """Return the exec-form CMD of the Dockerfile."""
    for line in (SERVICE_DIR / "Dockerfile").read_text().splitlines():
        if line.startswith("CMD "):
            return json.loads(line.removeprefix("CMD "))
    raise AssertionError("the Dockerfile has no CMD")


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait_ready(proc: subprocess.Popen[bytes], base_url: str) -> None:
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        assert proc.poll() is None, "uvicorn stopped during start"
        try:
            if httpx.get(f"{base_url}/readyz", timeout=1).status_code == 200:
                return
        except httpx.TransportError:
            pass
        time.sleep(0.1)
    raise AssertionError("uvicorn did not become ready")


def test_sigterm_ends_open_stream_and_stops_process_in_time(tmp_path: Path) -> None:
    """With one stream open, SIGTERM stops the process and the lifespan shutdown runs."""
    command = _image_command()
    assert command[0] == "uvicorn"
    args = command[1:]
    port = _free_port()
    args[args.index("--host") + 1] = "127.0.0.1"
    args[args.index("--port") + 1] = str(port)
    base_url = f"http://127.0.0.1:{port}"
    env = {
        **os.environ,
        "APP_DOMAIN": "example.com",
        "EVENT_DB_PATH": str(tmp_path / "events.db"),
        # No source is set, so the harvester sends no request.
        "GITHUB_USERNAME": "",
        "BLOG_RSS_URLS": "",
        # A free port, so the metrics listener of the lifespan can bind.
        "METRICS_PORT": str(_free_port()),
    }
    log_path = tmp_path / "uvicorn.log"
    with log_path.open("wb") as log:
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", *args],
            cwd=SERVICE_DIR,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    try:
        _wait_ready(proc, base_url)
        timeout = httpx.Timeout(5, read=STOP_LIMIT_SECONDS)
        with (
            httpx.Client(base_url=base_url, timeout=timeout) as client,
            connect_sse(client, "GET", "/api/stream/events") as source,
        ):
            events = source.iter_sse()
            next(events)
            proc.send_signal(signal.SIGTERM)
            start = time.monotonic()
            # The stream ends with its last chunk; a cut stream raises here.
            list(events)
        proc.wait(timeout=STOP_LIMIT_SECONDS)
        elapsed = time.monotonic() - start
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()

    log_text = log_path.read_text()
    assert elapsed < STOP_LIMIT_SECONDS
    assert "Background harvester terminated cleanly." in log_text
    # The stream ends with its last chunk, so uvicorn logs no incomplete response.
    assert "ERROR" not in log_text
    # --no-access-log: no line holds the client address of a request.
    assert "GET /api/stream/events" not in log_text

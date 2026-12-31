"""Tests for the probe endpoints and the Server-Sent Events stream."""

import asyncio
import json
import socket
import sqlite3
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import httpx2
import pytest
import uvicorn
from prometheus_client import REGISTRY

from src import main
from src.db import ActivityStore
from src.models import ActivityItem
from src.security import CONTENT_SECURITY_POLICY

STREAM = "/api/stream/events"


def _note(n: int) -> ActivityItem:
    """Return micro-note number n."""
    return ActivityItem(
        id=f"note-{n}",
        source="note",
        source_id=f"note-{n}",
        title=f"Note {n}",
        content=f"Note {n}",
        url=f"https://example.com/notes/note-{n}",
        tags=["note"],
    )


def _rowids(store: ActivityStore) -> dict[str, int]:
    """Return the SQLite rowid of each stored item, by item id."""
    with sqlite3.connect(store.db_path) as db:
        return dict(db.execute("SELECT id, rowid FROM activities"))


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ActivityStore:
    """Replace the service store with an empty store in a temporary directory."""
    temp_store = ActivityStore(str(tmp_path / "events.db"))
    asyncio.run(temp_store.initialize())
    monkeypatch.setattr(main, "store", temp_store)
    return temp_store


@pytest.fixture
def server_url(store: ActivityStore) -> Iterator[str]:
    """Serve the app with uvicorn in a thread and return its base URL.

    The httpx2 ASGI transport and the Starlette test client return a response
    only after the app ends it, so an open stream needs a real server.
    The lifespan does not run, so no harvester starts.
    """
    sock = socket.create_server(("127.0.0.1", 0))
    config = uvicorn.Config(main.app, lifespan="off", log_level="warning", timeout_graceful_shutdown=1)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        assert time.monotonic() < deadline, "uvicorn did not start"
        time.sleep(0.01)
    yield f"http://127.0.0.1:{sock.getsockname()[1]}"
    server.should_exit = True
    thread.join(timeout=10)


def _client(base_url: str, read_timeout: float = 5) -> httpx2.Client:
    return httpx2.Client(base_url=base_url, timeout=httpx2.Timeout(5, read=read_timeout))


def _next_items(
    events: Iterator[httpx2.ServerSentEvent], count: int
) -> list[httpx2.ServerSentEvent]:
    """Read events until count item events came, and return those item events."""
    items: list[httpx2.ServerSentEvent] = []
    for event in events:
        if json.loads(event.data).get("type") != "init":
            items.append(event)
        if len(items) == count:
            break
    return items


async def _get(path: str) -> httpx2.Response:
    """Send a GET request to the app in process, with no network and no lifespan."""
    transport = httpx2.ASGITransport(app=main.app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.get(path)


@pytest.fixture
def unopenable_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Replace the service store with a file that SQLite cannot open as a database.

    A path in a missing directory fails in aiosqlite.connect, and aiosqlite then
    stops its thread without a wait, so the thread can outlive the test loop.
    """
    path = tmp_path / "events.db"
    path.write_bytes(b"this is not a SQLite database file" * 4)
    monkeypatch.setattr(main, "store", ActivityStore(str(path)))


@pytest.mark.usefixtures("unopenable_store")
async def test_healthz_returns_200_without_store_access() -> None:
    """Liveness checks only the process, so a store failure does not restart the pod."""
    response = await _get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.usefixtures("unopenable_store")
async def test_readyz_returns_503_when_store_cannot_be_opened() -> None:
    """Readiness fails while the store cannot answer a query."""
    response = await _get("/readyz")

    assert response.status_code == 503


@pytest.mark.usefixtures("store")
async def test_readyz_returns_200_when_store_answers() -> None:
    response = await _get("/readyz")

    assert response.status_code == 200


@pytest.mark.usefixtures("store")
@pytest.mark.parametrize("value", ["abc", "-1"])
async def test_last_event_id_that_is_not_a_rowid_returns_422(value: str) -> None:
    transport = httpx2.ASGITransport(app=main.app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get(STREAM, headers={"Last-Event-ID": value})

    assert response.status_code == 422


def test_idle_stream_receives_named_ping_event_within_20_seconds(
    server_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The event named ping keeps an idle stream open through the 125 s edge limit."""
    monkeypatch.setattr(main, "STREAM_PING_SECONDS", 0.2)
    lines: list[str] = []
    ping: list[str] | None = None
    with _client(server_url, read_timeout=20) as client, client.stream("GET", STREAM) as response:
        start = time.monotonic()
        frame: list[str] = []
        for line in response.iter_lines():
            lines.append(line)
            if line != "":
                frame.append(line)
                continue
            if "event: ping" in frame:
                ping = frame
                break
            frame = []

    assert time.monotonic() - start < 20
    assert ping is not None, "the stream sent no event named ping"
    assert any(line.startswith("data:") and line[5:].strip() for line in ping)
    assert [line for line in lines if line.startswith(":")] == []


def test_stream_response_carries_security_and_cache_headers(server_url: str) -> None:
    with _client(server_url) as client, client.sse(STREAM) as source:
        headers = source.response.headers
        first = next(iter(source))

    assert headers["content-security-policy"] == CONTENT_SECURITY_POLICY
    assert headers["cache-control"] == "no-store"
    assert headers["x-accel-buffering"] == "no"
    assert json.loads(first.data) == {"type": "init"}


def test_reader_with_last_event_id_receives_only_items_stored_after_that_id(
    server_url: str, store: ActivityStore
) -> None:
    """A reader that connects again gets the items that came while it was away."""
    for n in (1, 2, 3):
        asyncio.run(store.save_activity(_note(n)))
    rowids = _rowids(store)
    headers = {"Last-Event-ID": str(rowids["note-1"])}

    with _client(server_url) as client, client.sse(STREAM, headers=headers) as source:
        items = _next_items(iter(source), 2)

    assert [json.loads(event.data)["id"] for event in items] == ["note-2", "note-3"]
    assert [event.id for event in items] == [str(rowids["note-2"]), str(rowids["note-3"])]


def test_new_reader_gets_init_id_then_only_items_stored_after_it_connects(
    server_url: str, store: ActivityStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The init event carries the start id, so a reader that saw no item can resume from it."""
    monkeypatch.setattr(main, "STREAM_POLL_SECONDS", 0.1)
    asyncio.run(store.save_activity(_note(1)))

    with _client(server_url) as client, client.sse(STREAM) as source:
        events = iter(source)
        init = next(events)
        asyncio.run(store.save_activity(_note(2)))
        items = _next_items(events, 1)

    rowids = _rowids(store)
    assert init.id == str(rowids["note-1"])
    assert [json.loads(event.data)["id"] for event in items] == ["note-2"]
    assert items[0].id == str(rowids["note-2"])


def test_last_event_id_after_newest_item_resumes_from_newest_item(
    server_url: str, store: ActivityStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """After a restore from backup, an old reader id can be higher than each rowid."""
    monkeypatch.setattr(main, "STREAM_POLL_SECONDS", 0.1)
    asyncio.run(store.save_activity(_note(1)))
    headers = {"Last-Event-ID": "99"}

    with _client(server_url) as client, client.sse(STREAM, headers=headers) as source:
        events = iter(source)
        init = next(events)
        asyncio.run(store.save_activity(_note(2)))
        items = _next_items(events, 1)

    assert init.id == str(_rowids(store)["note-1"])
    assert [json.loads(event.data)["id"] for event in items] == ["note-2"]


def _sse_clients() -> float:
    """Return the value of the open-stream gauge."""
    value = REGISTRY.get_sample_value("event_stream_sse_clients")
    assert value is not None, "the app exports no event_stream_sse_clients gauge"
    return value


def test_sse_clients_gauge_counts_open_stream(server_url: str) -> None:
    """The gauge goes up when a stream opens and down when the client closes it."""
    before = _sse_clients()

    with _client(server_url) as client, client.sse(STREAM) as source:
        # Keep a reference to the iterator: when it is collected, httpx2 closes the stream.
        events = iter(source)
        next(events)
        while_open = _sse_clients()

    assert while_open == before + 1
    # The server sees the disconnect a short time after the client closes.
    deadline = time.monotonic() + 5
    while _sse_clients() != before and time.monotonic() < deadline:
        time.sleep(0.01)
    assert _sse_clients() == before

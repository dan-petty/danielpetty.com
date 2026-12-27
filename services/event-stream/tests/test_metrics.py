"""Tests for the Prometheus series of the harvester and for the metrics listener (issue #28)."""

import asyncio
import time
from collections.abc import Callable
from pathlib import Path

import httpx2
import pytest
from prometheus_client import REGISTRY

from src import main, metrics
from src.db import ActivityStore
from src.harvester import ActivityHarvester

LAST_SUCCESS = "event_stream_harvest_last_success_timestamp_seconds"
FAILURES = "event_stream_harvest_failures_total"
SSE_CLIENTS = "event_stream_sse_clients"
GITHUB_USER = "octocat"
GITHUB_EVENTS_URL = f"https://api.github.com/users/{GITHUB_USER}/events/public?per_page=100"
FEED = "https://example.com/feed.xml"
BLOG_FEED = "https://blog.example.com/feed.xml"
README = Path(__file__).resolve().parent.parent / "README.md"

PUSH_EVENT = {
    "id": "111222",
    "type": "PushEvent",
    "created_at": "2026-09-14T15:00:00Z",
    "repo": {"name": "octocat/hello"},
    "payload": {"ref": "refs/heads/main", "head": "abc1234", "before": "0000000"},
}

RSS_FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Blog</title>
    <link>https://blog.example.com/</link>
    <description>Posts</description>
    <item>
      <title>Post</title>
      <link>https://blog.example.com/posts/one</link>
      <description>Body</description>
      <pubDate>Tue, 14 Sep 2021 12:00:00 +0200</pubDate>
    </item>
  </channel>
</rss>
"""

Reply = Callable[[httpx2.Request], httpx2.Response]


def _value(name: str, source: str | None = None) -> float | None:
    """Return the value of a series in the default registry, or None when it is missing."""
    labels = {} if source is None else {"source": source}
    return REGISTRY.get_sample_value(name, labels)


def _refused(request: httpx2.Request) -> httpx2.Response:
    raise httpx2.ConnectError("connection refused", request=request)


@pytest.fixture(autouse=True)
def _zero_gauges() -> None:
    """Start each case with no timestamp series and no open stream."""
    metrics.HARVEST_LAST_SUCCESS.clear()
    metrics.SSE_CLIENTS.set(0)


@pytest.fixture
async def store(tmp_path: Path) -> ActivityStore:
    temp_store = ActivityStore(str(tmp_path / "events.db"))
    await temp_store.initialize()
    return temp_store


def _github_harvester(store: ActivityStore, replies: list[Reply]) -> ActivityHarvester:
    """Return a GitHub harvester that answers each request with the next reply."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert str(request.url) == GITHUB_EVENTS_URL
        return replies.pop(0)(request)

    return ActivityHarvester(
        store, github_username=GITHUB_USER, transport=httpx2.MockTransport(handler)
    )


def _feed_harvester(store: ActivityStore, feeds: dict[str, Reply]) -> ActivityHarvester:
    """Return a feed harvester that answers each feed URL with its reply."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        return feeds[str(request.url)](request)

    return ActivityHarvester(store, rss_urls=list(feeds), transport=httpx2.MockTransport(handler))


@pytest.mark.parametrize(
    ("reply", "new_items"),
    [
        (lambda request: httpx2.Response(200, json=[PUSH_EVENT]), 1),
        (lambda request: httpx2.Response(200, json=[]), 0),
    ],
    ids=["new-items", "quiet"],
)
async def test_good_github_harvest_sets_timestamp_of_github(
    store: ActivityStore, reply: Reply, new_items: int
) -> None:
    """A harvest that completes stamps its source, also when it gets no new items."""
    harvester = _github_harvester(store, [reply])
    failures = _value(FAILURES, "github")
    start = time.time()

    assert await harvester.harvest_github() == new_items

    stamp = _value(LAST_SUCCESS, "github")
    assert stamp is not None
    assert stamp >= start
    assert _value(FAILURES, "github") == failures


@pytest.mark.parametrize(
    "failure",
    [
        lambda request: httpx2.Response(500, text="server error"),
        lambda request: httpx2.Response(403, text="rate limit exceeded"),
        lambda request: httpx2.Response(200, content=b"not json"),
        _refused,
    ],
    ids=["status-500", "status-403", "bad-json", "connect-error"],
)
async def test_failed_github_harvest_counts_and_keeps_old_timestamp(
    store: ActivityStore, failure: Reply
) -> None:
    harvester = _github_harvester(store, [lambda request: httpx2.Response(200, json=[]), failure])
    await harvester.harvest_github()
    stamp = _value(LAST_SUCCESS, "github")
    failures = _value(FAILURES, "github")
    assert stamp is not None
    assert failures is not None

    assert await harvester.harvest_github() == 0

    assert _value(FAILURES, "github") == failures + 1
    assert _value(LAST_SUCCESS, "github") == stamp


async def test_feed_series_use_the_host_of_the_feed_url(store: ActivityStore) -> None:
    """A good feed stamps its host. A failed feed counts under its host and keeps its stamp."""
    harvester = _feed_harvester(
        store,
        {
            FEED: _refused,
            BLOG_FEED: lambda request: httpx2.Response(200, content=RSS_FEED),
        },
    )
    failures = _value(FAILURES, "example.com")
    blog_failures = _value(FAILURES, "blog.example.com")
    assert failures is not None
    start = time.time()

    assert await harvester.harvest_rss() == 1

    assert _value(FAILURES, "example.com") == failures + 1
    assert _value(LAST_SUCCESS, "example.com") == 0
    blog_stamp = _value(LAST_SUCCESS, "blog.example.com")
    assert blog_stamp is not None
    assert blog_stamp >= start
    assert _value(FAILURES, "blog.example.com") == blog_failures


async def test_feed_with_error_status_counts_as_failure(store: ActivityStore) -> None:
    harvester = _feed_harvester(store, {FEED: lambda request: httpx2.Response(404)})
    failures = _value(FAILURES, "example.com")
    assert failures is not None

    await harvester.harvest_rss()

    assert _value(FAILURES, "example.com") == failures + 1
    assert _value(LAST_SUCCESS, "example.com") == 0


def test_each_configured_source_has_series_before_the_first_harvest(tmp_path: Path) -> None:
    """A source that never succeeds still has series, with the value 0."""
    ActivityHarvester(
        ActivityStore(str(tmp_path / "events.db")),
        github_username=GITHUB_USER,
        rss_urls=["https://init.example.com/feed.xml", " "],
    )

    assert _value(LAST_SUCCESS, "github") == 0
    assert _value(LAST_SUCCESS, "init.example.com") == 0
    assert _value(FAILURES, "init.example.com") == 0
    assert _value(FAILURES, "github") is not None


async def test_app_has_no_metrics_route() -> None:
    """Port 8000 is public through the proxy, so the app serves no metrics."""
    transport = httpx2.ASGITransport(app=main.app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/metrics")

    assert response.status_code == 404


class _ServerDouble:
    """Record the calls that stop the metrics listener."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def shutdown(self) -> None:
        self.calls.append("shutdown")

    def server_close(self) -> None:
        self.calls.append("server_close")


class _ThreadDouble:
    def __init__(self, server: _ServerDouble) -> None:
        self.server = server

    def join(self, timeout: float | None = None) -> None:
        self.server.calls.append("join")


async def test_lifespan_starts_listener_on_port_9090_and_stops_it(
    store: ActivityStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    server = _ServerDouble()
    ports: list[int] = []

    def start_http_server(port: int) -> tuple[_ServerDouble, _ThreadDouble]:
        ports.append(port)
        return server, _ThreadDouble(server)

    async def no_harvest() -> None:
        await asyncio.Event().wait()

    monkeypatch.setattr(main, "store", store)
    monkeypatch.setattr(main, "start_http_server", start_http_server)
    monkeypatch.setattr(main, "_background_harvest_loop", no_harvest)

    async with main.lifespan(main.app):
        assert ports == [9090]
        assert server.calls == []

    assert server.calls == ["shutdown", "server_close", "join"]


def _readme_metrics() -> dict[str, tuple[str, str]]:
    """Return the type and the labels of each row of the README metrics table."""
    text = README.read_text(encoding="utf-8")
    section = text.split("\n## Metrics\n", 1)[1].split("\n## ", 1)[0]
    rows = {}
    for line in section.splitlines():
        cells = [cell.strip().strip("`") for cell in line.strip().strip("|").split("|")]
        if line.startswith("| `event_stream_"):
            rows[cells[0]] = (cells[1], cells[2])
    return rows


def _exported_metrics() -> dict[str, tuple[str, str]]:
    """Return the type and the labels of each event_stream series in the default registry."""
    found = {}
    for family in REGISTRY.collect():
        if not family.name.startswith("event_stream_"):
            continue
        name = family.name + ("_total" if family.type == "counter" else "")
        labels = sorted({label for sample in family.samples for label in sample.labels})
        found[name] = (family.type, ", ".join(labels) or "none")
    return found


def test_readme_metrics_table_lists_each_metric_with_its_type_and_labels(tmp_path: Path) -> None:
    ActivityHarvester(ActivityStore(str(tmp_path / "events.db")), github_username=GITHUB_USER)

    assert _readme_metrics() == _exported_metrics()
    assert set(_readme_metrics()) == {LAST_SUCCESS, FAILURES, SSE_CLIENTS}

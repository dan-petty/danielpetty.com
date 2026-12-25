"""Tests for the RSS/Atom feed harvester: fetch timeout and date normalisation."""

import logging
from pathlib import Path

import httpx2
import pytest

from src.db import ActivityStore
from src.harvester import ActivityHarvester
from src.models import ActivityItem

BLOG_FEED = "https://blog.example.com/feed.xml"
SLOW_FEED = "https://slow.example.com/feed.xml"

RSS_FEED = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Blog</title>
    <link>https://blog.example.com/</link>
    <description>Posts</description>
    <item>
      <title>Dated post</title>
      <link>/posts/dated</link>
      <description>Body</description>
      <pubDate>Tue, 14 Sep 2021 12:00:00 +0200</pubDate>
    </item>
    <item>
      <title>Undated post</title>
      <link>https://blog.example.com/posts/undated</link>
      <description>No date</description>
    </item>
  </channel>
</rss>
"""

ATOM_FEED = b"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Blog</title>
  <id>https://blog.example.com/</id>
  <updated>2021-09-15T08:30:00Z</updated>
  <entry>
    <title>Updated only</title>
    <id>https://blog.example.com/posts/updated</id>
    <link href="https://blog.example.com/posts/updated"/>
    <updated>2021-09-15T10:30:00+02:00</updated>
    <summary>Body</summary>
  </entry>
</feed>
"""


def _github_item(event_id: str, created_at: str) -> ActivityItem:
    return ActivityItem(
        id=f"gh-{event_id}",
        source="github",
        source_id=event_id,
        title=f"Pushed {event_id}",
        content="Code updates pushed.",
        url=f"https://github.com/example/repo/commit/{event_id}",
        published_at=created_at,
        tags=["github"],
    )


async def _store(tmp_path: Path) -> ActivityStore:
    store = ActivityStore(str(tmp_path / "events.db"))
    await store.initialize()
    return store


def _harvester(store: ActivityStore, feeds: dict[str, bytes], urls: list[str]) -> ActivityHarvester:
    """Serve each feed URL from memory; any other URL times out."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = feeds.get(str(request.url))
        if body is None:
            raise httpx2.ReadTimeout("timed out", request=request)
        return httpx2.Response(200, content=body, headers={"Content-Type": "application/xml"})

    return ActivityHarvester(store, rss_urls=urls, transport=httpx2.MockTransport(handler))


async def test_rss_timeout_skips_feed_and_logs(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A feed that times out is skipped with an error; the next feed is still harvested."""
    store = await _store(tmp_path)
    timeouts: list[dict[str, float]] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        timeouts.append(request.extensions["timeout"])
        if str(request.url) == SLOW_FEED:
            raise httpx2.ReadTimeout("timed out", request=request)
        return httpx2.Response(200, content=RSS_FEED)

    harvester = ActivityHarvester(
        store, rss_urls=[SLOW_FEED, BLOG_FEED], transport=httpx2.MockTransport(handler)
    )

    with caplog.at_level(logging.ERROR, logger="src.harvester"):
        new_count = await harvester.harvest_rss()

    assert new_count == 1
    assert await store.count() == 1
    assert all(t["read"] == 10.0 and t["connect"] == 10.0 for t in timeouts)
    errors = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert len(errors) == 1
    assert SLOW_FEED in errors[0].getMessage()


async def test_rss_published_at_is_iso8601_utc_and_sorts_by_date(tmp_path: Path) -> None:
    """An RFC 822 pubDate is stored as ISO 8601 UTC and sorts by date against GitHub items."""
    store = await _store(tmp_path)
    await store.save_activity(_github_item("older", "2021-09-14T09:00:00Z"))
    await store.save_activity(_github_item("newer", "2021-09-14T11:00:00Z"))

    await _harvester(store, {BLOG_FEED: RSS_FEED}, [BLOG_FEED]).harvest_rss()

    items = await store.get_recent(limit=10)
    blog = [i for i in items if i.source == "blog"]
    assert len(blog) == 1
    assert blog[0].published_at == "2021-09-14T10:00:00Z"
    assert blog[0].url == "https://blog.example.com/posts/dated"
    assert [i.id for i in items] == ["gh-newer", blog[0].id, "gh-older"]


async def test_rss_entry_without_dates_is_not_stored(tmp_path: Path) -> None:
    """An entry with neither published_parsed nor updated_parsed is skipped."""
    store = await _store(tmp_path)

    new_count = await _harvester(store, {BLOG_FEED: RSS_FEED}, [BLOG_FEED]).harvest_rss()

    items = await store.get_recent(limit=10)
    assert new_count == 1
    assert [i.title for i in items] == ["Dated post"]
    assert all(i.published_at for i in items)


async def test_rss_falls_back_to_updated_date(tmp_path: Path) -> None:
    """An Atom entry with only an updated date is stored with that date in UTC."""
    store = await _store(tmp_path)

    await _harvester(store, {BLOG_FEED: ATOM_FEED}, [BLOG_FEED]).harvest_rss()

    items = await store.get_recent(limit=10)
    assert [i.published_at for i in items] == ["2021-09-15T08:30:00Z"]

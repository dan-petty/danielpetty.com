"""Asynchronous harvester for public developer activity and content feeds."""

import hashlib
import logging
import time
from typing import Any

import feedparser
import httpx2

from src import metrics
from src.db import ActivityStore
from src.models import ActivityItem

logger = logging.getLogger(__name__)


def _parse_github_push(event: dict[str, Any]) -> tuple[str, str, str]:
    """Extract title, content, and link for a GitHub PushEvent.

    The public Events API sends no commit list for a push, only ``ref``, ``head``
    and ``before``, so the item names the branch and links to the head commit.
    """
    repo = event.get("repo", {}).get("name", "unknown")
    payload = event.get("payload", {})
    ref = payload.get("ref", "refs/heads/main").replace("refs/heads/", "")
    title = f"Pushed to {repo} ({ref})"
    content = "Code updates pushed."

    head_sha = payload.get("head")
    url = f"https://github.com/{repo}/commit/{head_sha}" if head_sha else f"https://github.com/{repo}"
    return title, content, url


def _parse_github_release(event: dict[str, Any]) -> tuple[str, str, str]:
    """Extract title, content, and link for a GitHub ReleaseEvent."""
    repo = event.get("repo", {}).get("name", "unknown")
    release = event.get("payload", {}).get("release", {})
    tag = release.get("tag_name", "release")
    name = release.get("name") or tag
    title = f"Released {name} for {repo}"
    body = (release.get("body") or "New release published.")[:300]
    url = release.get("html_url") or f"https://github.com/{repo}/releases/tag/{tag}"
    return title, body, url


_PULL_REQUEST_VERBS = {"opened": "Opened", "merged": "Merged"}


def _parse_github_pull_request(event: dict[str, Any]) -> tuple[str, str, str] | None:
    """Extract title, content, and link for an opened or merged GitHub PullRequestEvent.

    The public Events API sends the action ``merged`` for a merge and a trimmed
    ``pull_request`` object with no title. Other actions return ``None``.
    ActivityHarvester sets the real title of a merged pull request.
    """
    repo = event.get("repo", {}).get("name", "unknown")
    payload = event.get("payload", {})
    verb = _PULL_REQUEST_VERBS.get(payload.get("action", ""))
    number = payload.get("number") or payload.get("pull_request", {}).get("number")
    if verb is None or number is None:
        return None
    title = f"{verb} pull request #{number} in {repo}"
    content = f"Pull request {verb.lower()}."
    return title, content, f"https://github.com/{repo}/pull/{number}"


def _parse_github_event(event: dict[str, Any]) -> ActivityItem | None:
    """Map a raw GitHub event payload to an ActivityItem.

    The last tag is the type of the event: push, pr-opened, pr-merged or release.
    """
    event_id = str(event.get("id", ""))
    event_type = event.get("type", "")
    created_at = event.get("created_at", "")
    repo_name = event.get("repo", {}).get("name", "")

    if event_type == "PushEvent":
        title, content, url = _parse_github_push(event)
        type_tag = "push"
    elif event_type == "ReleaseEvent":
        title, content, url = _parse_github_release(event)
        type_tag = "release"
    elif event_type == "PullRequestEvent":
        parsed = _parse_github_pull_request(event)
        if parsed is None:
            return None
        title, content, url = parsed
        type_tag = f"pr-{event['payload']['action']}"
    else:
        return None

    return ActivityItem(
        id=f"gh-{event_id}",
        source="github",
        source_id=event_id,
        title=title,
        content=content,
        url=url,
        published_at=created_at,
        tags=["github", "code", repo_name, type_tag],
    )


def _feed_source(feed_url: str) -> str:
    """Return the source label of a feed: the host of its URL."""
    return httpx2.URL(feed_url).host


class ActivityHarvester:
    """Polls external public platforms and persists incoming activity events.

    Each harvest of a source sets the metrics of that source (src.metrics). A
    harvest that completes sets the last success timestamp, also when it gets
    no new items. A harvest that fails adds 1 to the failure counter. A failed
    search for titles also adds 1, but its harvest completes.
    """

    def __init__(
        self,
        store: ActivityStore,
        github_username: str | None = None,
        github_token: str | None = None,
        rss_urls: list[str] | None = None,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        self.store = store
        self.github_username = github_username
        self.github_token = github_token
        self.rss_urls = rss_urls or []
        # The HTTP transport of each request. Tests give an httpx2.MockTransport.
        self.transport = transport
        # Each configured source exports its series with the value 0 before its
        # first harvest, so a source that never succeeds still has a series.
        for source in self._sources():
            metrics.HARVEST_LAST_SUCCESS.labels(source)
            metrics.HARVEST_FAILURES.labels(source)

    def _sources(self) -> list[str]:
        """Return the source label of each configured source."""
        sources = [metrics.GITHUB_SOURCE] if self.github_username else []
        sources += [_feed_source(url.strip()) for url in self.rss_urls if url.strip()]
        return sources

    async def _merged_titles(
        self, client: httpx2.AsyncClient, headers: dict[str, str]
    ) -> dict[str, str]:
        """Return the titles of the latest merged pull requests of the user by their page URL.

        One search covers all repositories. A failed search adds 1 to the failure counter and
        gives no title, so the harvest still saves its items.
        """
        query = f"author:{self.github_username} is:pr is:merged is:public"
        params = {"q": query, "sort": "updated", "order": "desc", "per_page": "100"}
        try:
            resp = await client.get(
                "https://api.github.com/search/issues", params=params, headers=headers
            )
            resp.raise_for_status()
            return {found["html_url"]: found["title"] for found in resp.json()["items"]}
        except (httpx2.HTTPError, OSError, ValueError, KeyError, TypeError) as exc:
            logger.error("Failed to search the titles of the pull requests: %s", exc)
            metrics.HARVEST_FAILURES.labels(metrics.GITHUB_SOURCE).inc()
            return {}

    async def harvest_github(self) -> int:
        """Fetch recent public GitHub events for user."""
        if not self.github_username:
            return 0

        url = f"https://api.github.com/users/{self.github_username}/events/public"
        headers = {"User-Agent": "DanielPetty-EventStream/0.1.0"}
        if self.github_token:
            headers["Authorization"] = f"token {self.github_token}"

        try:
            async with httpx2.AsyncClient(timeout=10.0, transport=self.transport) as client:
                resp = await client.get(url, headers=headers, params={"per_page": 100})
                if resp.status_code != 200:
                    logger.warning("GitHub API returned status %d: %s", resp.status_code, resp.text)
                    metrics.HARVEST_FAILURES.labels(metrics.GITHUB_SOURCE).inc()
                    return 0
                items = [item for item in map(_parse_github_event, resp.json()) if item]
                has_merge = any("pr-merged" in item.tags for item in items)
                titles = await self._merged_titles(client, headers) if has_merge else {}
        except (httpx2.HTTPError, OSError, ValueError, KeyError) as exc:
            logger.error("Failed to query GitHub events: %s", exc)
            metrics.HARVEST_FAILURES.labels(metrics.GITHUB_SOURCE).inc()
            return 0

        new_count = 0
        for item in items:
            merged = "pr-merged" in item.tags
            title = titles.get(item.url) if merged else None
            if title:
                item.content, item.title = f"{item.title}.", title
            # A title from an earlier search is better than the number of the pull request.
            if await self.store.save_activity(item, keep_text=merged and not title):
                new_count += 1

        metrics.HARVEST_LAST_SUCCESS.labels(metrics.GITHUB_SOURCE).set_to_current_time()
        return new_count

    async def harvest_rss(self) -> int:
        """Fetch and parse configured RSS/Atom feed entries."""
        new_count = 0
        async with httpx2.AsyncClient(
            timeout=10.0, follow_redirects=True, transport=self.transport
        ) as client:
            for feed_url in self.rss_urls:
                if not feed_url.strip():
                    continue
                source = _feed_source(feed_url.strip())
                try:
                    resp = await client.get(feed_url.strip())
                    resp.raise_for_status()
                    # content-location keeps relative entry links resolved against the feed URL.
                    headers = {**resp.headers, "content-location": str(resp.url)}
                    feed = feedparser.parse(resp.content, response_headers=headers)
                    for entry in feed.entries[:10]:
                        published_at = _rss_published_at(entry)
                        if published_at is None:
                            continue
                        link = entry.get("link", "")
                        entry_hash = hashlib.sha256(link.encode("utf-8")).hexdigest()[:16]
                        item = ActivityItem(
                            id=f"rss-{entry_hash}",
                            source="blog",
                            source_id=entry_hash,
                            title=entry.get("title", "Untitled Post"),
                            content=entry.get("summary", "")[:500],
                            url=link,
                            published_at=published_at,
                            tags=["blog", "article"],
                        )
                        saved = await self.store.save_activity(item)
                        if saved:
                            new_count += 1
                    metrics.HARVEST_LAST_SUCCESS.labels(source).set_to_current_time()
                except (httpx2.HTTPError, OSError, ValueError, KeyError) as exc:
                    logger.error("Failed to harvest feed %s: %s", feed_url, exc)
                    metrics.HARVEST_FAILURES.labels(source).inc()

        return new_count

    async def run_once(self) -> dict[str, int]:
        """Execute a single polling run across all configured sources."""
        gh_items = await self.harvest_github()
        rss_items = await self.harvest_rss()
        return {"github": gh_items, "rss": rss_items}


def _rss_published_at(entry: feedparser.FeedParserDict) -> str | None:
    """Return the entry date as ISO 8601 UTC, or None when the entry has no date.

    feedparser gives published_parsed and updated_parsed as UTC struct_time values.
    The format matches GitHub created_at, so the published_at text column sorts by date.
    """
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if parsed is None:
        return None
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", parsed)

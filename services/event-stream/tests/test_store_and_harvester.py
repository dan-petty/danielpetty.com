"""Unit tests for SQLite storage and harvester event mapping."""

import aiosqlite
import httpx2
import pytest

from src.db import ActivityStore
from src.harvester import ActivityHarvester, _parse_github_event, _parse_github_push
from src.models import ActivityItem


@pytest.mark.asyncio
async def test_store_lifecycle(tmp_path: pytest.TempPathFactory) -> None:
    """Validate database initialization, insertion, deduplication, and retrieval."""
    db_file = str(tmp_path / "test_events.db")
    store = ActivityStore(db_file)
    await store.initialize()

    item = ActivityItem(
        id="act-1",
        source="github",
        source_id="101",
        title="Initial commit",
        content="First commit message",
        url="https://example.com/commit/1",
        published_at="2026-09-14T10:00:00Z",
        tags=["git"],
    )

    # First insert returns True
    inserted = await store.save_activity(item)
    assert inserted is True

    # Duplicate source + source_id update
    item.title = "Initial commit updated"
    item.tags = ["git", "push"]
    await store.save_activity(item)

    items = await store.get_recent(limit=10)
    assert len(items) == 1
    assert items[0].title == "Initial commit updated"
    assert items[0].tags == ["git", "push"]
    assert await store.count() == 1

    fetched = await store.get_by_id("act-1")
    assert fetched is not None
    assert fetched.source_id == "101"


@pytest.mark.asyncio
async def test_initialize_enables_wal_journal_mode(tmp_path: pytest.TempPathFactory) -> None:
    """An initialized store keeps its database file in write-ahead log mode."""
    db_file = str(tmp_path / "wal_events.db")
    await ActivityStore(db_file).initialize()

    async with aiosqlite.connect(db_file) as db, db.execute("PRAGMA journal_mode") as cursor:
        row = await cursor.fetchone()

    assert row is not None
    assert row[0] == "wal"


def _push_event() -> dict:
    """Return a PushEvent in the current public Events API shape (no ``commits``)."""
    return {
        "id": "999888",
        "type": "PushEvent",
        "created_at": "2026-09-14T15:00:00Z",
        "repo": {"name": "dan-petty/danielpetty.com"},
        "payload": {
            "repository_id": 1234,
            "push_id": 5678,
            "ref": "refs/heads/main",
            "head": "def5678",
            "before": "abc1234",
        },
    }


def _pull_request_event(action: str) -> dict:
    """Return a PullRequestEvent in the current public Events API shape (no title)."""
    return {
        "id": "777666",
        "type": "PullRequestEvent",
        "created_at": "2026-09-14T16:00:00Z",
        "repo": {"name": "dan-petty/devops-cli"},
        "payload": {
            "action": action,
            "number": 42,
            "pull_request": {
                "id": 3001,
                "number": 42,
                "url": "https://api.github.com/repos/dan-petty/devops-cli/pulls/42",
                "base": {"ref": "main", "sha": "aaa111", "repo": {}},
                "head": {"ref": "fix/42-thing", "sha": "bbb222", "repo": {}},
            },
        },
    }


def test_parse_github_push() -> None:
    """A push without ``commits`` has no commit count and links to the head commit."""
    title, content, url = _parse_github_push(_push_event())
    assert title == "Pushed to dan-petty/danielpetty.com (main)"
    assert content == "Code updates pushed."
    assert url == "https://github.com/dan-petty/danielpetty.com/commit/def5678"


def test_parse_github_event() -> None:
    """Validate full GitHub event mapping."""
    item = _parse_github_event(_push_event())
    assert item is not None
    assert item.id == "gh-999888"
    assert item.source == "github"
    assert item.source_id == "999888"
    assert item.title == "Pushed to dan-petty/danielpetty.com (main)"
    assert item.tags == ["github", "code", "dan-petty/danielpetty.com", "push"]


def test_parse_github_release() -> None:
    """A release names its version and its repository, and has the type tag of a release."""
    event = {
        "id": "555444",
        "type": "ReleaseEvent",
        "created_at": "2026-09-14T17:00:00Z",
        "repo": {"name": "dan-petty/devops-cli"},
        "payload": {
            "action": "published",
            "release": {
                "tag_name": "v1.2.3",
                "html_url": "https://github.com/dan-petty/devops-cli/releases/tag/v1.2.3",
            },
        },
    }

    item = _parse_github_event(event)

    assert item is not None
    assert item.title == "Released v1.2.3 for dan-petty/devops-cli"
    assert item.tags == ["github", "code", "dan-petty/devops-cli", "release"]


@pytest.mark.parametrize(("action", "verb"), [("opened", "Opened"), ("merged", "Merged")])
def test_parse_github_pull_request(action: str, verb: str) -> None:
    """An opened or merged pull request names its number and links to the pull request page."""
    item = _parse_github_event(_pull_request_event(action))
    assert item is not None
    assert item.id == "gh-777666"
    assert item.title == f"{verb} pull request #42 in dan-petty/devops-cli"
    assert item.content == f"Pull request {action}."
    assert item.url == "https://github.com/dan-petty/devops-cli/pull/42"
    assert item.published_at == "2026-09-14T16:00:00Z"
    assert item.tags == ["github", "code", "dan-petty/devops-cli", f"pr-{action}"]


@pytest.mark.parametrize("action", ["labeled", "closed", "reopened"])
def test_parse_github_pull_request_other_actions_skipped(action: str) -> None:
    """Pull request actions other than opened and merged are skipped."""
    assert _parse_github_event(_pull_request_event(action)) is None


def _recording_harvester(
    store: ActivityStore, seen: list[httpx2.URL], reply: httpx2.Response
) -> ActivityHarvester:
    """Return a GitHub harvester that records each request URL and answers with one reply."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append(request.url)
        return reply

    return ActivityHarvester(
        store, github_username="dan-petty", transport=httpx2.MockTransport(handler)
    )


async def test_github_request_asks_for_100_events(tmp_path: pytest.TempPathFactory) -> None:
    """One harvest sends one events request with the query parameter per_page=100."""
    store = ActivityStore(str(tmp_path / "events.db"))
    await store.initialize()
    seen: list[httpx2.URL] = []
    harvester = _recording_harvester(store, seen, httpx2.Response(200, json=[]))

    assert await harvester.harvest_github() == 0

    assert len(seen) == 1
    assert str(seen[0]) == "https://api.github.com/users/dan-petty/events/public?per_page=100"
    assert dict(seen[0].params) == {"per_page": "100"}


async def test_failed_github_harvest_asks_for_100_events(tmp_path: pytest.TempPathFactory) -> None:
    """A harvest that gets status 500 sends one request with per_page=100 and stores nothing."""
    store = ActivityStore(str(tmp_path / "events.db"))
    await store.initialize()
    seen: list[httpx2.URL] = []
    harvester = _recording_harvester(store, seen, httpx2.Response(500, text="server error"))

    assert await harvester.harvest_github() == 0

    assert len(seen) == 1
    assert str(seen[0]) == "https://api.github.com/users/dan-petty/events/public?per_page=100"
    assert dict(seen[0].params) == {"per_page": "100"}
    assert await store.count() == 0


async def test_github_merge_at_position_60_reaches_the_store(
    tmp_path: pytest.TempPathFactory,
) -> None:
    """A merged pull request at position 60 of a 100-event answer is stored with pr-merged."""
    merge = _pull_request_event("merged")
    others = [{**_push_event(), "id": str(1000 + index)} for index in range(99)]
    events = [*others[:59], merge, *others[59:]]

    store = ActivityStore(str(tmp_path / "events.db"))
    await store.initialize()
    seen: list[httpx2.URL] = []
    harvester = _recording_harvester(store, seen, httpx2.Response(200, json=events))

    await harvester.harvest_github()

    item = await store.get_by_id("gh-777666")
    assert item is not None
    assert "pr-merged" in item.tags

"""Unit tests for SQLite storage and harvester event mapping."""

import pytest

from src.db import ActivityStore
from src.harvester import _parse_github_event, _parse_github_push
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
    await store.save_activity(item)

    items = await store.get_recent(limit=10)
    assert len(items) == 1
    assert items[0].title == "Initial commit updated"
    assert await store.count() == 1

    fetched = await store.get_by_id("act-1")
    assert fetched is not None
    assert fetched.source_id == "101"


def test_parse_github_push() -> None:
    """Validate GitHub PushEvent parser."""
    raw_event = {
        "repo": {"name": "dan-petty/devops-cli"},
        "payload": {
            "ref": "refs/heads/main",
            "commits": [{"message": "feat: add feature\n\nDetails"}],
            "head": "abc1234",
        },
    }
    title, content, url = _parse_github_push(raw_event)
    assert "1 commit" in title
    assert "feat: add feature" in content
    assert "abc1234" in url


def test_parse_github_event() -> None:
    """Validate full GitHub event mapping."""
    event = {
        "id": "999888",
        "type": "PushEvent",
        "created_at": "2026-09-14T15:00:00Z",
        "repo": {"name": "dan-petty/danielpetty.com"},
        "payload": {
            "ref": "refs/heads/main",
            "commits": [{"message": "init repo"}],
            "head": "def5678",
        },
    }
    item = _parse_github_event(event)
    assert item is not None
    assert item.id == "gh-999888"
    assert item.source == "github"
    assert item.source_id == "999888"

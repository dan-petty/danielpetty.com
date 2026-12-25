"""Tests for the public JSON Feed at /feed.json (issue #376)."""

from collections.abc import AsyncGenerator, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType

import httpx2
import pytest

from src import main
from src.db import ActivityStore
from src.models import ActivityItem

REPO = "example/repo"
NOW = datetime.now(UTC)


def _item(name: str, *, source: str = "github", kind: str = "pr-merged", **age: int) -> ActivityItem:
    """Return an item as the harvester stores it, with the given age (timedelta arguments)."""
    published = NOW - timedelta(**(age or {"hours": 1}))
    return ActivityItem(
        id=name,
        source=source,
        source_id=name,
        title=f"Title of {name}",
        content=f"Private text of {name}",
        url=f"https://github.com/{REPO}/pull/{name}",
        published_at=published.strftime("%Y-%m-%dT%H:%M:%SZ"),
        tags=["github", "code", REPO, kind],
    )


@pytest.fixture
async def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ActivityStore:
    """Replace the service store with an empty store in a temporary directory."""
    temp_store = ActivityStore(str(tmp_path / "events.db"))
    await temp_store.initialize()
    monkeypatch.setattr(main, "store", temp_store)
    return temp_store


@pytest.fixture
async def client(store: ActivityStore) -> AsyncGenerator[httpx2.AsyncClient]:
    """Serve the app on the temporary store, with no lifespan and no harvester."""
    transport = httpx2.ASGITransport(app=main.app)
    async with httpx2.AsyncClient(transport=transport, base_url="https://example.com") as http:
        yield http


async def _feed_ids(client: httpx2.AsyncClient) -> list[str]:
    """Return the ids of the feed items, in the order of the feed."""
    response = await client.get("/feed.json")
    assert response.status_code == 200
    return [item["id"] for item in response.json()["items"]]


async def test_feed_is_an_allow_list(client: httpx2.AsyncClient, store: ActivityStore) -> None:
    """Only merged pull requests and releases of GitHub are in the feed, newest first."""
    allowed = [_item("release", kind="release", hours=3), _item("merged", hours=2)]
    refused = [
        _item("push", kind="push"),
        _item("opened", kind="pr-opened"),
        _item("unknown-type", kind="gist"),
        # A note takes its tags from the caller, so the type tag alone gives no access.
        _item("note", source="note"),
        _item("blog", source="blog"),
        _item("photo", source="pixelfed"),
        _item("unknown-source", source="later-source"),
    ]
    for item in allowed + refused:
        await store.save_activity(item)

    assert await _feed_ids(client) == ["merged", "release"]


async def test_feed_leaves_out_items_older_than_14_days(
    client: httpx2.AsyncClient, store: ActivityStore
) -> None:
    """An item leaves the feed 14 days after its date, so an old repository name does too."""
    await store.save_activity(_item("inside", days=13, hours=23))
    await store.save_activity(_item("outside", days=14, minutes=1))

    assert await _feed_ids(client) == ["inside"]


async def test_refused_items_do_not_use_the_limit(
    client: httpx2.AsyncClient, store: ActivityStore
) -> None:
    """The filter applies before the limit of 50, so newer pushes do not hide the work."""
    for number in range(60):
        await store.save_activity(_item(f"push-{number}", kind="push", minutes=number))
        await store.save_activity(_item(f"merged-{number}", days=1, minutes=number))

    assert await _feed_ids(client) == [f"merged-{number}" for number in range(50)]


async def test_item_shows_only_the_public_fields(
    client: httpx2.AsyncClient, store: ActivityStore
) -> None:
    """An item has no release text and no time of day. Its tags name the repository and the type."""
    item = _item("release", kind="release", days=2)
    await store.save_activity(item)

    response = await client.get("/feed.json")

    assert response.json()["items"] == [
        {
            "id": "release",
            "url": item.url,
            "title": item.title,
            # JSON Feed 1.1 requires a content field, so the title is there again.
            "content_text": item.title,
            "date_published": f"{item.published_at[:10]}T00:00:00Z",
            "tags": ["github", "code", REPO, "release"],
        }
    ]
    assert item.content not in response.text


def test_feed_addresses_default_to_app_domain(
    main_with_env: Callable[..., ModuleType],
) -> None:
    """With no SITE_URL and no FEED_URL, the two addresses come from APP_DOMAIN."""
    module = main_with_env(APP_DOMAIN="example.com")

    assert module.SITE_URL == "https://example.com/"
    assert module.FEED_URL == "https://example.com/feed.json"


async def test_feed_does_not_name_app_domain_when_the_addresses_are_set(
    tmp_path: Path, main_with_env: Callable[..., ModuleType]
) -> None:
    """SITE_URL and FEED_URL replace each use of APP_DOMAIN in the body and in the headers."""
    module = main_with_env(
        APP_DOMAIN="private.example.org",
        SITE_URL="https://example.com",
        FEED_URL="https://api.example.com/feed.json",
        EVENT_DB_PATH=str(tmp_path / "events.db"),
    )
    await module.store.initialize()
    await module.store.save_activity(_item("merged"))
    transport = httpx2.ASGITransport(app=module.app)
    async with httpx2.AsyncClient(transport=transport, base_url="https://example.com") as http:
        response = await http.get("/feed.json")

    feed = response.json()
    assert feed["home_page_url"] == "https://example.com/"
    assert feed["feed_url"] == "https://api.example.com/feed.json"
    assert len(feed["items"]) == 1
    assert "private.example.org" not in response.text + str(response.headers)


async def test_feed_sends_the_cache_and_cors_headers(client: httpx2.AsyncClient) -> None:
    """A page on another origin can read the feed, and a cache can keep it for 5 minutes."""
    response = await client.get("/feed.json", headers={"Origin": "https://example.org"})

    assert response.headers["cache-control"] == "public, max-age=300"
    assert response.headers["access-control-allow-origin"] == "*"


@pytest.mark.parametrize(
    "path",
    ["/", "/api/activities", "/users/dan", "/users/dan/outbox", "/nodeinfo/2.0", "/readyz"],
)
async def test_other_routes_send_no_public_headers(client: httpx2.AsyncClient, path: str) -> None:
    """Only the feed is open to other origins and to shared caches."""
    response = await client.get(path, headers={"Origin": "https://example.org"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers
    assert "cache-control" not in response.headers


async def test_private_list_keeps_each_item(
    client: httpx2.AsyncClient, store: ActivityStore
) -> None:
    """The timeline page reads /api/activities, which gives each item with its text and time."""
    items = [
        _item("push", kind="push", hours=1),
        _item("note", source="note", kind="note", hours=2),
        _item("old", days=30),
    ]
    for item in items:
        await store.save_activity(item)

    response = await client.get("/api/activities")

    assert response.json() == [item.model_dump() for item in items]

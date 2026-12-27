"""Tests for the real title of a merged pull request (public-feed specification)."""

from collections.abc import Callable
from pathlib import Path

import httpx2
import pytest
from prometheus_client import REGISTRY

from src.db import ActivityStore
from src.harvester import ActivityHarvester
from src.models import ActivityItem

USER = "octocat"
REPOSITORY = "octocat/hello"
TITLE = "feat: greet the reader by name"
FALLBACK = f"Merged pull request #7 in {REPOSITORY}"

Reply = Callable[[], httpx2.Response]


def _event(action: str, number: int) -> dict:
    return {
        "id": f"{action}-{number}",
        "type": "PullRequestEvent",
        "created_at": "2026-09-14T16:00:00Z",
        "repo": {"name": REPOSITORY},
        "payload": {"action": action, "number": number, "pull_request": {"number": number}},
    }


def _found(*titles: tuple[int, str]) -> httpx2.Response:
    items = [
        {"html_url": f"https://github.com/{REPOSITORY}/pull/{number}", "title": title}
        for number, title in titles
    ]
    return httpx2.Response(200, json={"total_count": len(items), "items": items})


def _refused() -> httpx2.Response:
    raise httpx2.ConnectError("connection refused")


class GitHub:
    """A GitHub API that gives fixed events and one answer to each search."""

    def __init__(self, events: list[dict], search: Reply) -> None:
        self.events = events
        self.search = search
        self.searches: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.path == "/search/issues":
            self.searches.append(request)
            return self.search()
        return httpx2.Response(200, json=self.events)


@pytest.fixture
async def store(tmp_path: Path) -> ActivityStore:
    temp_store = ActivityStore(str(tmp_path / "events.db"))
    await temp_store.initialize()
    return temp_store


async def _harvest(store: ActivityStore, github: GitHub) -> dict[str, ActivityItem]:
    """Harvest one time, and return the stored items by their source ID."""
    harvester = ActivityHarvester(
        store, github_username=USER, github_token="t", transport=httpx2.MockTransport(github)
    )
    await harvester.harvest_github()
    return {item.source_id: item for item in await store.get_recent(limit=50)}


def _failures() -> float:
    return REGISTRY.get_sample_value("event_stream_harvest_failures_total", {"source": "github"}) or 0


async def test_merged_pull_request_has_its_real_title(store: ActivityStore) -> None:
    """The title comes from the search, and the text keeps the number and the repository."""
    github = GitHub([_event("merged", 7), _event("opened", 8)], lambda: _found((7, TITLE), (8, "x")))

    items = await _harvest(store, github)

    assert items["merged-7"].title == TITLE
    assert items["merged-7"].content == f"{FALLBACK}."
    assert items["opened-8"].title == f"Opened pull request #8 in {REPOSITORY}"


async def test_one_search_reads_only_public_merged_work_of_the_user(store: ActivityStore) -> None:
    """Many merges need one search, which asks for no private pull request."""
    github = GitHub([_event("merged", n) for n in range(1, 6)], lambda: _found((1, TITLE)))

    await _harvest(store, github)

    [search] = github.searches
    assert set(search.url.params["q"].split()) == {f"author:{USER}", "is:pr", "is:merged", "is:public"}
    assert search.url.params["sort"] == "updated"
    assert search.url.params["order"] == "desc"
    assert search.url.params["per_page"] == "100"
    assert search.headers["Authorization"] == "token t"


async def test_no_merge_sends_no_search(store: ActivityStore) -> None:
    github = GitHub([_event("opened", 8)], _refused)

    await _harvest(store, github)

    assert github.searches == []


@pytest.mark.parametrize(
    "search",
    [
        _refused,
        lambda: httpx2.Response(403, json={"message": "rate limit"}),
        lambda: httpx2.Response(200, text="<html>"),
        lambda: httpx2.Response(200, json={"message": "no items"}),
        lambda: httpx2.Response(200, json={"items": None}),
        lambda: httpx2.Response(200, json=[]),
    ],
    ids=["refused", "rate-limit", "not-json", "no-items", "null-items", "list"],
)
async def test_failed_search_keeps_titles_and_saves_items(store: ActivityStore, search: Reply) -> None:
    """A failed search counts as a failure. A stored title stays, and a new item gets the number."""
    await _harvest(store, GitHub([_event("merged", 7)], lambda: _found((7, TITLE))))
    before = _failures()

    items = await _harvest(store, GitHub([_event("merged", 7), _event("merged", 9)], search))

    assert items["merged-7"].title == TITLE
    assert items["merged-7"].content == f"{FALLBACK}."
    assert items["merged-9"].title == f"Merged pull request #9 in {REPOSITORY}"
    assert _failures() == before + 1


async def test_search_without_the_pull_request_keeps_its_title(store: ActivityStore) -> None:
    """An older pull request that leaves the search result keeps the title that it has."""
    await _harvest(store, GitHub([_event("merged", 7)], lambda: _found((7, TITLE))))

    items = await _harvest(store, GitHub([_event("merged", 7)], lambda: _found((9, "Other"))))

    assert items["merged-7"].title == TITLE


async def test_later_search_replaces_the_number(store: ActivityStore) -> None:
    """An item that was stored with its number gets the title from a later search."""
    first = await _harvest(store, GitHub([_event("merged", 7)], lambda: _found()))
    assert first["merged-7"].title == FALLBACK

    items = await _harvest(store, GitHub([_event("merged", 7)], lambda: _found((7, TITLE))))

    assert items["merged-7"].title == TITLE

"""Tests for the routes that resolve the ids and urls the service emits (issue #8)."""

from collections.abc import AsyncGenerator
from pathlib import Path

import httpx2
import pytest

from src import main
from src.db import ActivityStore
from src.models import ActivityItem

DOMAIN = "example.com"
AS_CONTEXT = "https://www.w3.org/ns/activitystreams"

GITHUB_ITEM = ActivityItem(
    id="gh-push-1",
    source="github",
    source_id="101",
    title="Pushed to main",
    content="Fixed bug",
    url="https://github.com/example/repo/commit/101",
    published_at="2026-09-14T10:00:00Z",
    tags=["git"],
)
NOTE_ITEM = ActivityItem(
    id="note-abc123",
    source="note",
    source_id="note-abc123",
    title="Hello <b>world</b>",
    content="A note with <script>alert(1)</script> & more",
    url=f"https://{DOMAIN}/notes/note-abc123",
    published_at="2026-09-14T11:00:00Z",
    tags=["note"],
)


@pytest.fixture
async def client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncGenerator[httpx2.AsyncClient]:
    """Serve the app on a temporary store with one GitHub item and one note."""
    store = ActivityStore(str(tmp_path / "events.db"))
    await store.initialize()
    await store.save_activity(GITHUB_ITEM)
    await store.save_activity(NOTE_ITEM)
    monkeypatch.setattr(main, "store", store)
    monkeypatch.setattr(main, "DOMAIN", DOMAIN)
    transport = httpx2.ASGITransport(app=main.app)
    async with httpx2.AsyncClient(transport=transport, base_url=f"https://{DOMAIN}") as http:
        yield http


@pytest.mark.parametrize("item", [GITHUB_ITEM, NOTE_ITEM], ids=["github", "note"])
async def test_get_object_returns_note(client: httpx2.AsyncClient, item: ActivityItem) -> None:
    """GET /objects/<id> returns the Note with that id."""
    response = await client.get(f"/objects/{item.id}")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/activity+json")
    body = response.json()
    assert body["@context"] == AS_CONTEXT
    assert body["type"] == "Note"
    assert body["id"] == f"https://{DOMAIN}/objects/{item.id}"
    assert body["attributedTo"] == f"https://{DOMAIN}/users/{main.ACTOR}"
    assert body["url"] == item.url


async def test_get_activity_returns_create(client: httpx2.AsyncClient) -> None:
    """GET /activities/<id> returns the Create activity that wraps the Note."""
    response = await client.get(f"/activities/{GITHUB_ITEM.id}")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/activity+json")
    body = response.json()
    assert body["@context"] == AS_CONTEXT
    assert body["type"] == "Create"
    assert body["id"] == f"https://{DOMAIN}/activities/{GITHUB_ITEM.id}"
    assert body["actor"] == f"https://{DOMAIN}/users/{main.ACTOR}"
    assert body["object"]["id"] == f"https://{DOMAIN}/objects/{GITHUB_ITEM.id}"


async def test_get_note_page_returns_html(client: httpx2.AsyncClient) -> None:
    """GET /notes/<id> returns an HTML page that links to the Note object."""
    response = await client.get(f"/notes/{NOTE_ITEM.id}")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    page = response.text
    alternate = (
        '<link rel="alternate" type="application/activity+json" '
        f'href="https://{DOMAIN}/objects/{NOTE_ITEM.id}">'
    )
    assert alternate in page
    assert "<title>Hello &lt;b&gt;world&lt;/b&gt;</title>" in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; more" in page
    assert "<script>" not in page


async def test_note_page_shows_script_title_as_text(client: httpx2.AsyncClient) -> None:
    """A note title that holds a script tag shows as text, not as markup."""
    note = NOTE_ITEM.model_copy(
        update={"id": "note-script", "source_id": "note-script", "title": "<script>x()</script>"}
    )
    await main.store.save_activity(note)

    response = await client.get(f"/notes/{note.id}")

    assert response.status_code == 200
    assert "<title>&lt;script&gt;x()&lt;/script&gt;</title>" in response.text
    assert "<h1>&lt;script&gt;x()&lt;/script&gt;</h1>" in response.text
    assert "<script>" not in response.text


@pytest.mark.parametrize(
    "path",
    [
        "/objects/missing",
        "/activities/missing",
        "/notes/missing",
        # A GitHub item has an off-site url, so the service has no note page for it.
        f"/notes/{GITHUB_ITEM.id}",
    ],
)
async def test_unknown_id_returns_404(client: httpx2.AsyncClient, path: str) -> None:
    """An id that the service did not emit at the path returns 404."""
    response = await client.get(path)
    assert response.status_code == 404


async def test_every_emitted_own_domain_uri_resolves(client: httpx2.AsyncClient) -> None:
    """Each id and url in the outbox under the own domain returns 200."""
    outbox = (await client.get(f"/users/{main.ACTOR}/outbox")).json()
    uris = set()
    for activity in outbox["orderedItems"]:
        uris.update({activity["id"], activity["object"]["id"], activity["object"]["url"]})
    own = sorted(uri for uri in uris if uri.startswith(f"https://{DOMAIN}/"))
    # Two activity ids, two object ids and the url of the note.
    assert len(own) == 5
    for uri in own:
        response = await client.get(uri.removeprefix(f"https://{DOMAIN}"))
        assert response.status_code == 200, uri

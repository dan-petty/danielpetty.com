"""Tests for the static assets that the service serves: their cache policy and their version.

The issue is #354: `/static` files had no `Cache-Control`, and the templates held a hand-set
`?v=2` query that a person had to raise after each static change.
"""

import re
import shutil
from collections.abc import AsyncGenerator
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import httpx2
import pytest

from src import main
from src.db import ActivityStore
from src.models import ActivityItem
from src.static_assets import STATIC_CACHE_CONTROL, STATIC_DIR, static_version

REPO = Path(__file__).resolve().parents[3]
EVENT_STREAM_SRC = Path(__file__).resolve().parents[1] / "src"
STYLESHEET = EVENT_STREAM_SRC / "static" / "style.css"
FRONT_PAGE_ICON = REPO / "site" / "favicon.svg"
ICONS = (
    EVENT_STREAM_SRC / "static" / "favicon.svg",
    REPO / "k8s" / "pixelfed" / "gallery" / "site" / "favicon.svg",
)
TEMPLATES = (EVENT_STREAM_SRC / "templates" / "index.html", EVENT_STREAM_SRC / "templates" / "note.html")
DOCUMENTS = (REPO / "README.md", REPO / "services" / "event-stream" / "README.md")
CACHE_CONTROL = "public, max-age=31536000, immutable"
STATIC_QUERY = "v={{ static_version }}"

NOTE_ITEM = ActivityItem(
    id="note-static-1",
    source="note",
    source_id="note-static-1",
    title="A note",
    content="Text of the note",
    url="https://example.com/notes/note-static-1",
    published_at="2026-09-14T11:00:00Z",
    tags=["note"],
)


def test_stylesheet_has_no_trailing_whitespace() -> None:
    """No line of the stylesheet ends with a space or a tab."""
    lines = STYLESHEET.read_text(encoding="utf-8").splitlines()
    offenders = [
        f"line {number}: {line!r}"
        for number, line in enumerate(lines, start=1)
        if line != line.rstrip()
    ]

    assert offenders == []


async def _get(path: str) -> httpx2.Response:
    """Send a GET request to the app in process, with no network and no lifespan."""
    transport = httpx2.ASGITransport(app=main.app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.get(path)


@pytest.mark.parametrize("path", ["/static/style.css", "/static/app.js"])
async def test_static_file_carries_the_cache_policy(path: str) -> None:
    """Each static file response has status 200 and the documented cache header."""
    response = await _get(path)

    assert response.status_code == 200
    assert response.headers["cache-control"] == CACHE_CONTROL
    assert STATIC_CACHE_CONTROL == CACHE_CONTROL


@pytest.mark.parametrize("path", ["/static/missing.css", "/", "/staticfoo"])
async def test_error_and_non_static_response_have_no_cache_policy(path: str) -> None:
    """A 404 under `/static/` and a path outside `/static/` receive no immutable header."""
    response = await _get(path)

    assert response.headers.get("cache-control") != CACHE_CONTROL


def _paragraphs(text: str) -> list[str]:
    """Split a Markdown text into paragraphs with one space for each run of white space."""
    return [" ".join(block.split()) for block in re.split(r"\n\s*\n", text)]


@pytest.mark.parametrize(
    "document", DOCUMENTS, ids=[str(path.relative_to(REPO)) for path in DOCUMENTS]
)
def test_document_states_the_static_cache_policy(document: Path) -> None:
    """Both documents state the cache policy for `/static` and neither says `/static` sets none."""
    text = document.read_text(encoding="utf-8")
    policy = f"Cache-Control: {CACHE_CONTROL}"
    flat = " ".join(text.split())

    assert any("/static" in paragraph and policy in paragraph for paragraph in _paragraphs(text))
    assert not re.search(
        r"/static[^.]*sets no\s+`?Cache-Control`?|sets no\s+`?Cache-Control`?[^.]*/static", flat
    )


def test_static_version_follows_static_content(tmp_path: Path) -> None:
    """A temporary copy has the source version, and a changed file changes the version."""
    source = static_version()
    copy = tmp_path / "static"
    shutil.copytree(STATIC_DIR, copy)

    assert static_version(copy) == source

    changed = copy / "style.css"
    changed.write_text(changed.read_text(encoding="utf-8") + "\n/* changed */\n", encoding="utf-8")

    assert static_version(copy) != source


@pytest.fixture
async def client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AsyncGenerator[httpx2.AsyncClient]:
    """Serve the app on a temporary store with one note."""
    store = ActivityStore(str(tmp_path / "events.db"))
    await store.initialize()
    await store.save_activity(NOTE_ITEM)
    monkeypatch.setattr(main, "store", store)
    transport = httpx2.ASGITransport(app=main.app)
    async with httpx2.AsyncClient(transport=transport, base_url="https://example.com") as http:
        yield http


class _StaticLinks(HTMLParser):
    """Collect each stylesheet, icon and script address of a page."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "link" and values.get("rel") in {"icon", "stylesheet"} and values.get("href"):
            self.links.append(values["href"] or "")
        if tag == "script" and values.get("src"):
            self.links.append(values["src"] or "")


@pytest.mark.parametrize("icon", ICONS, ids=lambda path: str(path.relative_to(REPO)))
def test_icon_copy_is_the_front_page_icon(icon: Path) -> None:
    """Each server page origin serves a copy of the front-page icon."""
    assert icon.read_bytes() == FRONT_PAGE_ICON.read_bytes()


@pytest.mark.parametrize("path", ["/", f"/notes/{NOTE_ITEM.id}"], ids=["timeline", "note"])
async def test_rendered_page_links_carry_the_static_version(
    client: httpx2.AsyncClient, path: str
) -> None:
    """Each `/static` link of a rendered page has `v` equal to the computed version."""
    response = await client.get(path)

    assert response.status_code == 200
    scan = _StaticLinks()
    scan.feed(response.text)
    static_links = [link for link in scan.links if urlsplit(link).path.startswith("/static/")]
    version = static_version()

    assert static_links != []
    for link in static_links:
        assert parse_qs(urlsplit(link).query) == {"v": [version]}, link


def unversioned_static_links(name: str, text: str) -> list[str]:
    """Return `<name>: <link>` for each `/static` link with no `v={{ static_version }}` query."""
    scan = _StaticLinks()
    scan.feed(text)
    faults = []
    for link in scan.links:
        parts = urlsplit(link)
        if not parts.path.startswith("/static/"):
            continue
        if parts.query != STATIC_QUERY:
            faults.append(f"{name}: {link}")
    return faults


@pytest.mark.parametrize(
    "template", TEMPLATES, ids=[str(path.relative_to(REPO)) for path in TEMPLATES]
)
def test_template_links_each_static_file_with_the_version(template: Path) -> None:
    """Each template links each `/static` file with the query of the computed static version."""
    faults = unversioned_static_links(
        str(template.relative_to(REPO)), template.read_text(encoding="utf-8")
    )

    assert faults == []


def test_unversioned_static_link_names_template_and_link() -> None:
    """The template link check names the template and the link of a missing or fixed version."""
    text = (
        '<link rel="stylesheet" href="/static/style.css">\n'
        '<script src="/static/app.js?v=2"></script>'
    )

    assert unversioned_static_links("synthetic.html", text) == [
        "synthetic.html: /static/style.css",
        "synthetic.html: /static/app.js?v=2",
    ]

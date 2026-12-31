"""Tests for the timeline page that the settings fill in (issue #27)."""

from collections.abc import Callable
from html.parser import HTMLParser
from types import ModuleType

import httpx2

LoadMain = Callable[..., ModuleType]


class _Links(HTMLParser):
    """Collect the href of each link and the content of each meta tag."""

    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []
        self.meta: dict[str, str] = {}
        self.alternates: dict[str, str] = {}
        self.anchors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get("href"):
            self.hrefs.append(values["href"] or "")
        if tag == "link" and values.get("rel") == "alternate":
            self.alternates[values.get("type") or ""] = values.get("href") or ""
        if tag == "a" and values.get("href"):
            self.anchors.append(values["href"] or "")
        if tag == "meta" and values.get("name"):
            self.meta[values["name"] or ""] = values.get("content") or ""


async def _index(main: ModuleType) -> tuple[str, _Links]:
    """Get the timeline page of the app in process, with no network and no lifespan."""
    transport = httpx2.ASGITransport(app=main.app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    links = _Links()
    links.feed(response.text)
    return response.text, links


async def test_handle_comes_from_settings(main_with_env: LoadMain) -> None:
    """The page shows the handle of ACTOR_NAME and APP_DOMAIN, and no other domain."""
    main = main_with_env(APP_DOMAIN="example.com", ACTOR_NAME="dan")

    page, links = await _index(main)

    assert '<span>@dan@example.com</span>' in page
    assert "danielpetty.com" not in page.replace("github.com/dan-petty/danielpetty.com/", "")
    assert "/users/dan" in links.hrefs


async def test_page_names_its_feeds(main_with_env: LoadMain) -> None:
    """The head names the JSON feed and the actor, and the page links the feed and NodeInfo."""
    main = main_with_env(ACTOR_NAME="dan")

    _, links = await _index(main)

    assert links.alternates["application/json"] == "/feed.json"
    assert links.alternates["application/activity+json"] == "/users/dan"
    assert "/feed.json" in links.anchors
    assert "/nodeinfo/2.0" in links.anchors


async def test_names_come_from_settings(main_with_env: LoadMain) -> None:
    """DISPLAY_NAME gives the page description, and GITHUB_USERNAME the GitHub link."""
    main = main_with_env(DISPLAY_NAME="Ada Example", GITHUB_USERNAME="ada-example")

    page, links = await _index(main)

    assert links.meta["description"].endswith("for Ada Example")
    assert "<h1>Ada Example</h1>" in page
    assert "https://github.com/ada-example" in links.hrefs


async def test_no_pixelfed_link_without_pixelfed_url(main_with_env: LoadMain) -> None:
    """With no PIXELFED_URL, the page has no Pixelfed link."""
    main = main_with_env()

    _, links = await _index(main)

    assert not [href for href in links.hrefs if "pixelfed" in href.lower()]


async def test_pixelfed_link_with_pixelfed_url(main_with_env: LoadMain) -> None:
    """With PIXELFED_URL, the page links to that URL."""
    main = main_with_env(PIXELFED_URL="https://pixelfed.example.com/")

    _, links = await _index(main)

    assert "https://pixelfed.example.com/" in links.hrefs


async def test_settings_text_shows_as_text(main_with_env: LoadMain) -> None:
    """The template escapes each value, so markup in a setting does not become markup."""
    main = main_with_env(DISPLAY_NAME="<script>alert(1)</script>", ACTOR_NAME='dan"><b>')

    page, _ = await _index(main)

    assert "<h1>&lt;script&gt;alert(1)&lt;/script&gt;</h1>" in page
    assert "<script>alert(1)" not in page
    assert '"><b>' not in page

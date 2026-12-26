"""Tests for the Content-Security-Policy that the app sets on its responses."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import httpx2
import pytest

from src.main import TEMPLATES_DIR, app
from src.security import CONTENT_SECURITY_POLICY


async def _get(path: str) -> httpx2.Response:
    """Send a GET request to the app in process, with no network and no lifespan."""
    transport = httpx2.ASGITransport(app=app)
    async with httpx2.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.get(path)


def _directives(policy: str) -> dict[str, list[str]]:
    """Split a policy into a map of directive name to source list."""
    directives: dict[str, list[str]] = {}
    for part in policy.split(";"):
        tokens = part.split()
        if tokens:
            directives[tokens[0]] = tokens[1:]
    return directives


class _PageScan(HTMLParser):
    """Collect the inline code and the outside origins of a page."""

    def __init__(self) -> None:
        super().__init__()
        self.inline_scripts = 0
        self.style_elements = 0
        self.inline_attributes: list[str] = []
        self.stylesheet_origins: set[str] = set()
        self.script_origins: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        for name, _ in attrs:
            if name == "style" or name.startswith("on"):
                self.inline_attributes.append(f"{tag}[{name}]")
        if tag == "style":
            self.style_elements += 1
        if tag == "script":
            if values.get("src"):
                self.script_origins.add(_origin(values["src"]))
            else:
                self.inline_scripts += 1
        if tag == "link" and values.get("rel") == "stylesheet" and values.get("href"):
            self.stylesheet_origins.add(_origin(values["href"]))


def _origin(url: str) -> str:
    """Return the origin of an outside URL, or 'self' for a same-origin path."""
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}" if parts.netloc else "'self'"


@pytest.mark.parametrize("path", ["/", "/static/style.css", "/static/app.js", "/nodeinfo/2.0"])
async def test_responses_carry_content_security_policy(path: str) -> None:
    """Each response of the app carries the policy, so it holds behind any proxy."""
    response = await _get(path)

    assert response.status_code == 200
    assert response.headers["content-security-policy"] == CONTENT_SECURITY_POLICY


async def test_error_response_carries_content_security_policy() -> None:
    """A 404 response carries the policy too."""
    response = await _get("/users/somebody-else")

    assert response.status_code == 404
    assert response.headers["content-security-policy"] == CONTENT_SECURITY_POLICY


def test_policy_blocks_inline_code_and_unknown_origins() -> None:
    """The policy starts from 'self' and never allows inline code."""
    directives = _directives(CONTENT_SECURITY_POLICY)

    assert directives["default-src"] == ["'self'"]
    assert "'unsafe-inline'" not in CONTENT_SECURITY_POLICY
    assert "'unsafe-eval'" not in CONTENT_SECURITY_POLICY
    assert "*" not in CONTENT_SECURITY_POLICY.split()


async def test_policy_allows_only_the_two_font_origins() -> None:
    """The policy of a response names the two origins of Google Fonts and no other outside origin.

    The pages load the font style sheet from the first origin and the font files from the second.
    """
    response = await _get("/")
    directives = _directives(response.headers["content-security-policy"])
    outside = {
        (name, source)
        for name, sources in directives.items()
        for source in sources
        if source not in {"'self'", "'none'"}
    }

    assert outside == {
        ("style-src", "https://fonts.googleapis.com"),
        ("font-src", "https://fonts.gstatic.com"),
    }
    assert "'self'" in directives["style-src"]
    assert "'self'" in directives["font-src"]


@pytest.mark.parametrize("template", ["index.html", "note.html"])
def test_page_templates_load_only_what_the_policy_allows(template: str) -> None:
    """Each page has no inline code and loads only from allowed origins."""
    scan = _PageScan()
    scan.feed(Path(TEMPLATES_DIR / template).read_text(encoding="utf-8"))
    directives = _directives(CONTENT_SECURITY_POLICY)
    default = directives["default-src"]

    assert scan.inline_scripts == 0
    assert scan.style_elements == 0
    assert scan.inline_attributes == []
    assert scan.script_origins <= {"'self'"}
    assert scan.script_origins <= set(directives.get("script-src", default))
    assert scan.stylesheet_origins <= set(directives.get("style-src", default))

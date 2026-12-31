"""Tests of the static front page in `site/`, which GitHub Pages publishes (issue #375).

The page set takes its look from the design base that `devops design export` writes to
`site/assets/design`. `devops design export --check` compares that copy, so no test here does.
"""

import re
import struct
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

import pytest
from test_design_base import (
    BASE_FILES,
    REPO,
    _base_variables,
    _breakpoints,
    _component_classes,
    _declarations,
    _stylesheet,
    _tokens,
    _value_faults,
)

SITE = REPO / "site"
BASE = SITE / "assets" / "design"
STYLESHEET = SITE / "assets" / "site.css"
INDEX = SITE / "index.html"
NOT_FOUND = SITE / "404.html"
DEVSECOPS = SITE / "devsecops.html"
KUBERNETES = SITE / "kubernetes.html"
GITLAB = SITE / "gitlab.html"
SERVICE_PAGES = (DEVSECOPS, KUBERNETES, GITLAB)
PAGES = (INDEX, NOT_FOUND, *SERVICE_PAGES)
ADDRESS = "https://danielpetty.com/"
POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self'; "
    "base-uri 'none'; form-action 'none'"
)
# Only the front page reads the public feed.
POLICIES = {INDEX: f"{POLICY}; connect-src https://api.danielpetty.com", NOT_FOUND: POLICY} | dict.fromkeys(SERVICE_PAGES, POLICY)


class _Document(HTMLParser):
    """Collect each start tag of a page with its attributes, in the order of the file."""

    def __init__(self, file: Path) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str]]] = []
        self.feed(file.read_text(encoding="utf-8"))

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, {name: value or "" for name, value in attrs}))

    def values(self, tag: str, name: str) -> list[str]:
        return [attrs[name] for found, attrs in self.tags if found == tag and name in attrs]

    def meta(self, key: str) -> str:
        """Return the content of the one `meta` element with this name, property or http-equiv."""
        found = [
            attrs["content"]
            for tag, attrs in self.tags
            if tag == "meta" and key in (attrs.get("name"), attrs.get("property"), attrs.get("http-equiv"))
        ]
        assert len(found) == 1, f"{key}: {found}"
        return found[0]

    def assets(self) -> list[str]:
        """Return each address that the browser loads with the page."""
        links = [
            attrs["href"]
            for tag, attrs in self.tags
            if tag == "link" and attrs.get("rel") != "canonical"
        ]
        return links + [attrs["src"] for _, attrs in self.tags if "src" in attrs]


def reported_pages(links: list[str]) -> list[str]:
    """Return the page address that each link to a new issue of this repository gives in its text."""
    issues = "https://github.com/dan-petty/danielpetty.com/issues/new?"
    texts = [parse_qs(urlsplit(link).query)["body"][0] for link in links if link.startswith(issues)]
    return [text.removeprefix("Page: ") for text in texts]


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_each_asset_is_a_file_of_the_site_with_a_relative_address(page: Path) -> None:
    """A relative address works on the project address of GitHub Pages and on the final domain."""
    assets = _Document(page).assets()

    assert assets != []
    assert [a for a in assets if urlsplit(a).scheme or urlsplit(a).netloc or a.startswith("/")] == []
    assert [a for a in assets if not (page.parent / a).is_file()] == []


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_page_loads_fonts_then_the_base_then_its_stylesheet(page: Path) -> None:
    """The faces and the design base come from the export, and the page stylesheet is the last."""
    links = [
        attrs["href"]
        for tag, attrs in _Document(page).tags
        if tag == "link" and attrs.get("rel") == "stylesheet"
    ]

    assert links == [f"assets/design/{file}" for file in ("fonts.css", *BASE_FILES)] + ["assets/site.css"]


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_page_sets_the_policy_before_it_loads_a_file(page: Path) -> None:
    """The policy permits this origin and the feed only, and the HTML holds no script and no style."""
    document = _Document(page)
    names = [tag for tag, _ in document.tags]
    policy = next(i for i, (_, a) in enumerate(document.tags) if a.get("http-equiv"))

    assert document.meta("Content-Security-Policy") == POLICIES[page]
    assert policy < names.index("link")
    assert {"style", "base", "iframe", "form"} & set(names) == set()
    assert [tag for tag, attrs in document.tags if "style" in attrs] == []
    assert [a for tag, a in document.tags if tag == "script" and "src" not in a] == []


def test_front_page_loads_one_deferred_script() -> None:
    """The script starts after the HTML, so a slow feed holds back no part of the page."""
    scripts = [attrs for tag, attrs in _Document(INDEX).tags if tag == "script"]

    assert scripts == [{"src": "assets/live.js", "defer": ""}]
    assert "script" not in [tag for tag, _ in _Document(NOT_FOUND).tags]


def test_recent_work_is_complete_with_no_script() -> None:
    """Only the static text shows until the script hides it. The rest of the block is hidden."""
    document = _Document(INDEX)
    parts = {attrs["id"]: attrs for _, attrs in document.tags if attrs.get("id", "").startswith("recent-")}
    script = (SITE / "assets" / "live.js").read_text(encoding="utf-8")
    text = INDEX.read_text(encoding="utf-8")

    assert "hidden" not in parts["recent-static"]
    assert [name for name in ("list", "live", "unavailable") if "hidden" not in parts[f"recent-{name}"]] == []
    assert set(re.findall(r'"(recent-[a-z]+)"', script)) - set(parts) == set()
    assert "The live list is not available now." in text
    assert "https://github.com/dan-petty/danielpetty.com" in text[text.index('id="recent"') : text.index('id="contact"')]


def test_status_of_recent_work_is_a_live_region() -> None:
    """The region is in the page from the start, so a screen reader reads the text that the script shows."""
    text = INDEX.read_text(encoding="utf-8")
    region = re.search(r'<div role="status">(.*?)\n        </div>', text, re.DOTALL)

    assert region is not None
    assert 'id="recent-live"' in region.group(1)
    assert 'id="recent-unavailable"' in region.group(1)
    assert "recent-list" not in region.group(1)


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_page_uses_only_the_components_of_the_base(page: Path) -> None:
    """The design base defines each `phosphor-` class of the page."""
    used = {
        name
        for _, attrs in _Document(page).tags
        for name in attrs.get("class", "").split()
        if name.startswith("phosphor-")
    }

    assert used != set()
    assert used - _component_classes(BASE) == set()


def test_page_stylesheet_reads_only_base_variables() -> None:
    """The page stylesheet has no literal color, font, length or time, no variable of its own, and
    no rule for a component of the base."""
    variables = _base_variables(BASE)
    faults = []
    for rule in _stylesheet(STYLESHEET):
        if rule.type == "at-rule":
            widths = {t.serialize() for t in _tokens(rule.prelude) if t.type == "dimension"}
            faults.extend(f"@{rule.at_keyword} {width}" for width in widths - _breakpoints(BASE))
            continue
        selector = "".join(token.serialize() for token in rule.prelude).strip()
        if "phosphor-" in selector:
            faults.append(f"{selector}: the design base owns this class")
        for declaration in _declarations(rule):
            at = f"line {declaration.source_line}: {declaration.name}"
            if declaration.name.startswith("--"):
                faults.append(f"{at}: the stylesheet declares a variable")
            faults.extend(f"{at}: {fault}" for fault in _value_faults(declaration, variables))

    assert faults == []


def test_hero_tells_who_what_availability_and_contact() -> None:
    """The first section holds the four facts that a visitor needs."""
    text = INDEX.read_text(encoding="utf-8")
    hero = text[text.index('id="top"') : text.index("</section>")]

    assert re.search(r"<h1[^>]*>Daniel Petty</h1>", hero)
    assert "DevSecOps engineer and cloud consultant" in hero
    assert "Available for hire" in hero
    assert 'href="mailto:contact@danielpetty.com"' in hero


def test_services_section_tells_what_work_the_owner_takes_on() -> None:
    """The section has one card for each of the four services, and the menu links to it."""
    text = INDEX.read_text(encoding="utf-8")
    start = text.index('<section id="services"')
    section = text[start : text.index("</section>", start)]
    menu = text[text.index('<ul class="phosphor-menu__list">') : text.index('id="top"')]

    assert ">Services</h2>" in section
    assert "Independent consulting, project by project." in section
    assert re.findall(r"<h3>(.*?)</h3>", section) == [
        "DevSecOps and compliance",
        "Kubernetes that costs less to run",
        "CI/CD and developer platforms",
        "Cloud moves without downtime",
    ]
    assert 'href="#services"' in menu


@pytest.mark.parametrize("page", (INDEX, *SERVICE_PAGES), ids=lambda page: page.name)
def test_wording_leads_with_the_service(page: Path) -> None:
    """The text names the service or the result, so it has no first person such as "I" or "my"."""
    body = page.read_text(encoding="utf-8").partition("<body")[2]
    text = re.sub(r"<[^>]+>", " ", body)

    assert re.findall(r"\b(?:I|[Mm]y|me|[Ww]e|[Oo]ur)\b", text) == []


def test_title_and_preview_titles_agree() -> None:
    """A search result and a link preview show the same title, which names the work."""
    document = _Document(INDEX)
    title = re.search(r"<title>(.*?)</title>", INDEX.read_text(encoding="utf-8"))

    assert title is not None
    assert title.group(1) == "Daniel Petty: DevSecOps engineer and cloud consultant"
    assert document.meta("og:title") == document.meta("twitter:title") == title.group(1)


def test_each_link_inside_the_page_has_its_target() -> None:
    """Each `#name` address names an id of the page."""
    document = _Document(INDEX)
    ids = {attrs["id"] for _, attrs in document.tags if "id" in attrs}
    targets = {a.removeprefix("#") for a in document.values("a", "href") if a.startswith("#")}

    assert targets != set()
    assert targets - ids == set()


def test_link_preview_gives_absolute_addresses_and_the_true_size() -> None:
    """A preview service reads the tags with no page address, so each address is absolute."""
    document = _Document(INDEX)
    image = SITE / urlsplit(document.meta("og:image")).path.lstrip("/")
    header = image.read_bytes()[:24]

    assert document.meta("og:url") == ADDRESS
    assert document.values("link", "href")[0] == ADDRESS
    assert document.meta("og:image") == document.meta("twitter:image") == f"{ADDRESS}og-image.png"
    assert header[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", header[16:24]) == (1200, 630)
    assert (document.meta("og:image:width"), document.meta("og:image:height")) == ("1200", "630")
    assert 0 < len(document.meta("description")) <= 160
    assert document.meta("description") == document.meta("og:description")
    assert document.meta("description") == document.meta("twitter:description")


@pytest.mark.parametrize("page", (INDEX, *SERVICE_PAGES), ids=lambda page: page.name)
def test_page_has_one_report_link_with_its_own_address(page: Path) -> None:
    """A footer that a new page copies must not send a report about another page."""
    document = _Document(page)

    assert reported_pages(document.values("a", "href")) == [document.meta("og:url")]


@pytest.mark.parametrize("page", SERVICE_PAGES, ids=lambda page: page.name)
def test_service_page_has_its_own_address_title_and_description(page: Path) -> None:
    """A search engine and a link preview show the service, not the front page."""
    document = _Document(page)
    front = _Document(INDEX)
    title = re.search(r"<title>(.*?)</title>", page.read_text(encoding="utf-8"))
    description = document.meta("description")

    assert title is not None
    assert document.meta("og:title") == document.meta("twitter:title") == title.group(1)
    assert title.group(1) != front.meta("og:title")
    assert document.meta("og:description") == document.meta("twitter:description") == description
    assert description != front.meta("description")
    assert 0 < len(description) <= 160
    assert document.values("link", "href")[0] == document.meta("og:url") == f"{ADDRESS}{page.name}"


@pytest.mark.parametrize("page", SERVICE_PAGES, ids=lambda page: page.name)
def test_service_page_explains_the_work_with_no_script(page: Path) -> None:
    """The page has the problem, the approach, an example and the contact, and the front page links it."""
    document = _Document(page)
    ids = [attrs["id"] for tag, attrs in document.tags if tag == "section"]
    targets = {a.removeprefix("#") for a in document.values("a", "href") if a.startswith("#")}
    front_ids = {attrs["id"] for _, attrs in _Document(INDEX).tags if "id" in attrs}
    front_targets = {a[3:] for a in document.values("a", "href") if a.startswith("./#")}

    assert [i for i in ids if i in ("problem", "approach", "example", "contact")] == [
        "problem",
        "approach",
        "example",
        "contact",
    ]
    assert "script" not in [tag for tag, _ in document.tags]
    assert "mailto:contact@danielpetty.com" in document.values("a", "href")
    assert targets - {attrs["id"] for _, attrs in document.tags if "id" in attrs} == set()
    assert front_targets - front_ids == set()
    assert _Document(INDEX).values("a", "href").count(page.name) == 1


def test_crawler_files_name_the_final_address() -> None:
    """`robots.txt` names the sitemap, and the sitemap holds each page that a visitor can find."""
    sitemap = ElementTree.parse(SITE / "sitemap.xml")
    addresses = [node.text for node in sitemap.iter() if node.tag.endswith("}loc")]

    assert f"Sitemap: {ADDRESS}sitemap.xml" in (SITE / "robots.txt").read_text(encoding="utf-8")
    assert addresses == [ADDRESS, *(f"{ADDRESS}{page.name}" for page in SERVICE_PAGES)]
    assert _Document(NOT_FOUND).meta("robots") == "noindex"

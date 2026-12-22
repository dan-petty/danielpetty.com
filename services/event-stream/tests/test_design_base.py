"""Tests that the gallery and the event stream take their look from the design base (issue #349).

The design base is the five CSS files that `devops design export` of dan-petty/devops-cli writes.
Each page set keeps a copy at its own origin. A page stylesheet holds only the rules that the base
does not give, and it reads each color, font, size, space, radius and time from a base variable.
"""

import re
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest
import tinycss2
from tinycss2 import color4

REPO = Path(__file__).resolve().parents[3]
GALLERY = REPO / "k8s" / "pixelfed" / "gallery" / "site"
EVENT_STREAM = REPO / "services" / "event-stream" / "src"
EVENT_STREAM_BASE = EVENT_STREAM / "static" / "design"

# The order in which a page loads the files of the design base.
BASE_FILES = (
    "tokens-base.css",
    "tokens-light.css",
    "tokens-dark.css",
    "tokens-dark-explicit.css",
    "phosphor.css",
)

# A value of one of these properties is a base variable, or `inherit`.
FONT_PROPERTIES = {"font", "font-family", "font-size", "font-weight", "line-height", "letter-spacing"}
# A value of one of these properties has no percentage: it is zero, a keyword or a base variable.
TOKEN_ONLY = re.compile(r"^(font-size|border(-[a-z]+)*-radius)$")
# A share of the free space of a grid is no length.
FREE_UNITS = {"fr"}
COLOR_KEYWORDS = {"transparent", "currentcolor"}
COLOR_FUNCTIONS = {"color-mix", "light-dark"}


@dataclass(frozen=True)
class Page:
    """One page: its file, its stylesheet, and how a stylesheet address becomes a file."""

    file: Path
    stylesheet: Path
    base_dir: Path
    components: frozenset[str]

    def linked_file(self, href: str) -> Path:
        """Return the file that a same-origin address of this page names, with or with no query."""
        path = urlsplit(href).path
        if path.startswith("/static/"):
            return EVENT_STREAM / "static" / path.removeprefix("/static/")
        return self.file.parent / path


GALLERY_PAGE = Page(
    file=GALLERY / "index.html",
    stylesheet=GALLERY / "gallery.css",
    base_dir=GALLERY,
    components=frozenset({"phosphor-menu", "phosphor-screen", "phosphor-button"}),
)
TIMELINE_PAGE = Page(
    file=EVENT_STREAM / "templates" / "index.html",
    stylesheet=EVENT_STREAM / "static" / "style.css",
    base_dir=EVENT_STREAM_BASE,
    components=frozenset(
        {"phosphor-menu", "phosphor-rule", "phosphor-screen", "phosphor-button-88x31"}
    ),
)
NOTE_PAGE = Page(
    file=EVENT_STREAM / "templates" / "note.html",
    stylesheet=EVENT_STREAM / "static" / "style.css",
    base_dir=EVENT_STREAM_BASE,
    components=frozenset({"phosphor-screen", "phosphor-button"}),
)
PAGES = (GALLERY_PAGE, TIMELINE_PAGE, NOTE_PAGE)
STYLESHEETS = (GALLERY_PAGE.stylesheet, TIMELINE_PAGE.stylesheet)
# A script gives these parts their class: the cards of the timeline and the categories of the gallery.
SCRIPTS = {
    EVENT_STREAM / "static" / "app.js": {"phosphor-card", "phosphor-card__id", "phosphor-screen"},
    GALLERY / "gallery.js": {"phosphor-menu__item"},
}


def _name(path: Path) -> str:
    return str(path.relative_to(REPO))


def _rules(nodes: list) -> list:
    """Return each style rule and each at-rule of a rule list, also the ones inside an at-rule."""
    found = []
    for node in nodes:
        if node.type == "qualified-rule":
            found.append(node)
        elif node.type == "at-rule":
            found.append(node)
            if node.content is not None:
                inner = tinycss2.parse_rule_list(
                    node.content, skip_comments=True, skip_whitespace=True
                )
                found.extend(_rules(inner))
    return found


def _stylesheet(path: Path) -> list:
    nodes = tinycss2.parse_stylesheet(
        path.read_text(encoding="utf-8"), skip_comments=True, skip_whitespace=True
    )
    assert [node for node in nodes if node.type == "error"] == []
    return _rules(nodes)


def _declarations(rule) -> list:
    nodes = tinycss2.parse_blocks_contents(rule.content, skip_comments=True, skip_whitespace=True)
    return [node for node in nodes if node.type == "declaration"]


def _tokens(nodes: list) -> list:
    """Return each token of a value, also the ones inside a function or a block."""
    found = []
    for node in nodes:
        found.append(node)
        inner = getattr(node, "arguments", None) or getattr(node, "content", None)
        if isinstance(inner, list):
            found.extend(_tokens(inner))
    return found


def _base_variables(base_dir: Path) -> set[str]:
    """Return the name of each variable that the token files of a base copy declare."""
    names = set()
    for file in BASE_FILES[:-1]:
        for rule in _stylesheet(base_dir / file):
            if rule.type == "qualified-rule":
                names.update(declaration.name for declaration in _declarations(rule))
    return names


def _breakpoints(base_dir: Path) -> set[str]:
    text = (base_dir / "tokens-base.css").read_text(encoding="utf-8")
    return set(re.findall(r"--breakpoint-[a-z]+:\s*([0-9.]+[a-z]+);", text))


def _is_color(token) -> bool:
    if token.type == "ident" and token.lower_value in COLOR_KEYWORDS:
        return False
    if token.type == "function" and token.lower_name in COLOR_FUNCTIONS:
        return True
    return token.type in {"ident", "hash", "function"} and color4.parse_color(token) is not None


def _value_faults(declaration, variables: set[str]) -> list[str]:
    """Return what a declaration takes from a source other than a base variable."""
    faults = []
    tokens = [token for token in _tokens(declaration.value) if token.type != "whitespace"]
    reads_variable = False
    for token in tokens:
        if token.type == "dimension" and token.value != 0 and token.lower_unit not in FREE_UNITS:
            faults.append(f"literal {token.serialize()}")
        elif _is_color(token):
            faults.append(f"literal color {token.serialize()}")
        elif token.type == "function" and token.lower_name == "var":
            reads_variable = True
            name = next(part.value for part in token.arguments if part.type == "ident")
            if name not in variables:
                faults.append(f"variable {name} is not in the design base")
        elif token.type == "percentage" and TOKEN_ONLY.match(declaration.lower_name):
            faults.append(f"literal {token.serialize()}")
    if declaration.lower_name in FONT_PROPERTIES:
        # A font value is `inherit`, or it is made of base variables only: a literal face after
        # a variable is a fault also.
        parts = [token for token in declaration.value if token.type != "whitespace"]
        inherits = [token.serialize() for token in parts] == ["inherit"]
        from_base = all(
            token.type == "function" and token.lower_name in {"var", "calc"} for token in parts
        )
        if not inherits and not (reads_variable and from_base):
            faults.append("font value is not a base variable")
    return faults


class _PageScan(HTMLParser):
    """Collect the stylesheet and script addresses of a page in their order, each class name,
    and each style that the page holds itself."""

    def __init__(self) -> None:
        super().__init__()
        self.stylesheets: list[str] = []
        self.scripts: list[str] = []
        self.classes: set[str] = set()
        self.own_styles: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        self.classes.update((values.get("class") or "").split())
        if tag == "link" and values.get("rel") == "stylesheet" and values.get("href"):
            self.stylesheets.append(values["href"] or "")
        if tag == "script" and values.get("src"):
            self.scripts.append(values["src"] or "")
        if tag == "style":
            self.own_styles.append("<style>")
        if "style" in values:
            self.own_styles.append(f"{tag}[style]")


def _scan(page: Page) -> _PageScan:
    scan = _PageScan()
    scan.feed(page.file.read_text(encoding="utf-8"))
    return scan


class _IdScan(HTMLParser):
    """Collect the tag and attributes of the first element of each id."""

    def __init__(self) -> None:
        super().__init__()
        self.elements: dict[str, tuple[str, dict[str, str | None]]] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get("id") is not None:
            self.elements.setdefault(values["id"] or "", (tag, values))


def _element(page: Page, id: str) -> tuple[str, dict[str, str | None]]:
    scan = _IdScan()
    scan.feed(page.file.read_text(encoding="utf-8"))
    assert id in scan.elements, f"{_name(page.file)} has no element with id {id}"
    return scan.elements[id]


def _component_classes(base_dir: Path) -> set[str]:
    text = (base_dir / "phosphor.css").read_text(encoding="utf-8")
    return set(re.findall(r"\.(phosphor-[A-Za-z0-9_-]+)", text))


@pytest.mark.parametrize("file", BASE_FILES)
def test_both_page_sets_hold_the_same_design_base(file: str) -> None:
    """The gallery and the event stream serve one version of each file of the design base."""
    assert (GALLERY / file).read_bytes() == (EVENT_STREAM_BASE / file).read_bytes()


@pytest.mark.parametrize("stylesheet", STYLESHEETS, ids=_name)
def test_page_stylesheet_reads_only_base_variables(stylesheet: Path) -> None:
    """A page stylesheet has no literal color, font, length or time, and no variable of its own."""
    base_dir = GALLERY if stylesheet.is_relative_to(GALLERY) else EVENT_STREAM_BASE
    variables = _base_variables(base_dir)
    breakpoints = _breakpoints(base_dir)
    faults = []
    for rule in _stylesheet(stylesheet):
        line = f"line {rule.source_line}"
        if rule.type == "at-rule":
            widths = {
                token.serialize() for token in _tokens(rule.prelude) if token.type == "dimension"
            }
            faults.extend(f"{line}: @{rule.at_keyword} width {width}" for width in widths - breakpoints)
            continue
        for declaration in _declarations(rule):
            at = f"line {declaration.source_line}: {declaration.name}"
            if declaration.name.startswith("--"):
                faults.append(f"{at}: the stylesheet declares a variable")
            faults.extend(f"{at}: {fault}" for fault in _value_faults(declaration, variables))

    assert faults == []


@pytest.mark.parametrize("stylesheet", STYLESHEETS, ids=_name)
def test_page_stylesheet_has_no_rule_for_a_base_component(stylesheet: Path) -> None:
    """The design base owns each `phosphor-` class: a page stylesheet names none in a selector."""
    selectors = [
        tinycss2.serialize(rule.prelude).strip()
        for rule in _stylesheet(stylesheet)
        if rule.type == "qualified-rule"
    ]

    assert [selector for selector in selectors if "phosphor-" in selector] == []


@pytest.mark.parametrize("page", PAGES, ids=lambda page: _name(page.file))
def test_page_loads_the_design_base_before_its_stylesheet(page: Page) -> None:
    """A page links the five base files in their order, from its own origin, then its stylesheet."""
    local = [href for href in _scan(page).stylesheets if not urlsplit(href).netloc]
    files = [page.linked_file(href) for href in local]

    assert files == [page.base_dir / file for file in BASE_FILES] + [page.stylesheet]
    assert [file for file in files if not file.is_file()] == []


@pytest.mark.parametrize("page", [TIMELINE_PAGE, NOTE_PAGE], ids=lambda page: _name(page.file))
def test_event_stream_page_loads_the_font_stylesheet_of_the_gallery(page: Page) -> None:
    """The one stylesheet from another origin is the font stylesheet that the gallery page loads."""
    fonts = [href for href in _scan(GALLERY_PAGE).stylesheets if urlsplit(href).netloc]

    assert len(fonts) == 1
    assert urlsplit(fonts[0]).netloc == "fonts.googleapis.com"
    assert [href for href in _scan(page).stylesheets if urlsplit(href).netloc] == fonts


@pytest.mark.parametrize("page", PAGES, ids=lambda page: _name(page.file))
def test_page_marks_its_components_with_base_classes(page: Page) -> None:
    """A page gives each component a class that the design base defines."""
    used = {name for name in _scan(page).classes if name.startswith("phosphor-")}

    assert page.components <= used
    assert used - _component_classes(page.base_dir) == set()


@pytest.mark.parametrize("script", SCRIPTS, ids=_name)
def test_script_marks_its_components_with_base_classes(script: Path) -> None:
    """A script that builds a part of a page gives it a class that the design base defines."""
    used = set(re.findall(r"phosphor-[A-Za-z0-9_-]+", script.read_text(encoding="utf-8")))
    base_dir = GALLERY if script.is_relative_to(GALLERY) else EVENT_STREAM_BASE

    assert SCRIPTS[script] <= used
    assert used - _component_classes(base_dir) == set()


@pytest.mark.parametrize("page", PAGES, ids=lambda page: _name(page.file))
def test_page_holds_no_style_of_its_own(page: Page) -> None:
    """A page has no `style` element and no `style` attribute: each rule is in a style sheet."""
    assert _scan(page).own_styles == []


def test_gallery_configmap_holds_each_file_of_the_page() -> None:
    """The ConfigMap of the gallery lists each file of the page folder, so each link has its file.

    The tests and `package.json` are for Node, and the page does not load them.
    """
    kustomization = (GALLERY.parent / "kustomization.yaml").read_text(encoding="utf-8")
    listed = set(re.findall(r"^\s+- site/(\S+)$", kustomization, re.MULTILINE))
    served = {
        file.name
        for file in GALLERY.iterdir()
        if not file.name.endswith(".test.js") and file.name != "package.json"
    }
    scan = _scan(GALLERY_PAGE)
    linked = {href for href in scan.stylesheets + scan.scripts if not urlsplit(href).netloc}

    assert listed == served
    assert linked <= listed


def test_event_stream_static_links_have_one_version() -> None:
    """Each `/static` link of a template has the query `?v=<number>`, and each has one number.

    `/static` sets no `Cache-Control`, so a browser or a proxy can keep a file under its address.
    A new number is a new address: a returning visitor then gets the files of one version.
    """
    versions = set()
    for page in (TIMELINE_PAGE, NOTE_PAGE):
        scan = _scan(page)
        links = [href for href in scan.stylesheets + scan.scripts if href.startswith("/static/")]
        assert links != []
        for href in links:
            match = re.fullmatch(r"v=(\d+)", urlsplit(href).query)
            assert match is not None, f"{_name(page.file)}: {href} has no version query"
            versions.add(match.group(1))

    assert len(versions) == 1


def test_event_stream_handle_badge_is_a_keyboard_button() -> None:
    """The handle badge is a native button, so Enter and Space fire its click copy handler."""
    tag, attrs = _element(TIMELINE_PAGE, "handleBadge")
    script = (EVENT_STREAM / "static" / "app.js").read_text(encoding="utf-8")

    assert tag == "button"
    assert attrs.get("type") == "button"
    assert re.search(r"""handleBadge\.addEventListener\(\s*['"]click['"]""", script)

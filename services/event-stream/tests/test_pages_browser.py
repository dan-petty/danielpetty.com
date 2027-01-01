"""Tests that open the gallery and the event stream pages in Chromium (issue #355).

Each page opens at two widths in the light and the dark theme. The checks find a sideways scroll, a
text pair below 4.5:1 and a control with no focus indicator. No request leaves the browser: the
app itself answers for the event stream, and the route handler gives the other files and fixtures.
"""

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from urllib.parse import SplitResult, urljoin, urlsplit

import pytest
from anyio.from_thread import start_blocking_portal
from fastapi.testclient import TestClient
from playwright.sync_api import Browser, BrowserContext, Error, Page, Route, expect
from playwright.sync_api import TimeoutError as BrowserTimeout
from test_design_base import GALLERY
from test_front_page import reported_pages

from src.models import ActivityItem

EVENT_STREAM_URL = "https://example.com"
GALLERY_URL = "https://photos.example.com/gallery/"
WIDTHS = (400, 1280)
THEMES = ("light", "dark")
MIN_CONTRAST = 4.5
# The time in which a page shows its data. A page with a broken script never does.
LOAD_LIMIT_MS = 10_000
# One word that is wider than a phone and has no place for a line break.
LONG_WORD = "0123456789abcdef" * 8

# The address of each view, and the element that shows when the view has its data.
VIEWS = {
    "gallery": (GALLERY_URL, ".tile"),
    "gallery-empty": (GALLERY_URL, "#status:text('There are no photos')"),
    "gallery-viewer": (f"{GALLERY_URL}#101-0", "#viewer[open]"),
    "timeline": (f"{EVENT_STREAM_URL}/", ".activity-card"),
    "timeline-empty": (f"{EVENT_STREAM_URL}/", ".activity-title:text('Event Stream Initialized')"),
    "note": (f"{EVENT_STREAM_URL}/notes/note-1", ".note-page"),
}

ACTIVITIES = [
    ActivityItem(
        id=f"{source}-1",
        source=source,
        source_id="1",
        title=f"An activity of {source} {LONG_WORD}",
        content=f"The first line.\nThe second line has {LONG_WORD}.",
        url="https://example.com/activity",
        published_at="2026-12-01T12:00:00+00:00",
        tags=["pr-merged", "example/a-repository-with-a-long-name", "kubernetes"],
    )
    for source in ("github", "pixelfed", "blog", "note")
]

PHOTO = '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="480"/>'
MEDIA = {101: "photo.jpg", 102: "clip.mp4", 103: "moving.gif"}
POSTS = [
    {
        "id": str(number),
        "visibility": "public",
        "url": f"https://photos.example.com/p/ada/{number}",
        "content_text": f"The caption of photo {number} {LONG_WORD}",
        "account": {"username": "ada", "url": "https://photos.example.com/ada"},
        "tags": [{"name": name} for name in ("landscape", "wildlife", "mountains", "timelapse")],
        "media_attachments": [
            {
                "type": "video" if file.endswith(".mp4") else "image",
                "url": f"https://photos.example.com/storage/m/{file}",
                "preview_url": f"https://photos.example.com/storage/m/{file}_thumb.jpg",
            }
        ],
    }
    for number, file in MEDIA.items()
]
# The viewer makes one zoom object for a photo. The object of this script draws nothing.
ZOOM_SCRIPT = "globalThis.OpenSeadragon = () => ({ addHandler() {}, destroy() {} });"

# A stream that a test opens and closes with an event of its own. The browser would connect again.
STREAM_SCRIPT = """globalThis.EventSource = class extends EventTarget {
  static CLOSED = 2;
  readyState = 0;
  constructor() { super(); globalThis.stream = this; }
};"""

# Give each different pair of a text color and a ground of the page, with one element that has it.
# A canvas paints each layer over the layer below, so it reads each color form and each alpha. Each
# color of a gradient is a ground also, such as a band of a screen panel. The feed holes at the edge
# of a panel are no ground, because no text is there. The opacity of an element fades its text and
# its ground into the color below it, so each ground has a function that gives the color in view.
TEXT_PAIRS = r"""() => {
  const context = new OffscreenCanvas(1, 1).getContext('2d', { willReadFrequently: true });
  const paint = (ground, color, alpha = 1) => {
    for (const [style, share] of [[ground, 1], [color, alpha]]) {
      context.globalAlpha = share;
      context.fillStyle = style;
      context.fillRect(0, 0, 1, 1);
    }
    return `rgb(${context.getImageData(0, 0, 1, 1).data.slice(0, 3).join(', ')})`;
  };
  const root = getComputedStyle(document.documentElement);
  const hole = root.getPropertyValue('--color-hole') || 'transparent';
  const pairs = new Map();
  const texts = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (texts.nextNode()) {
    const text = texts.currentNode.data.trim();
    const element = texts.currentNode.parentElement;
    if (text === '' || !element.checkVisibility({ opacityProperty: true, visibilityProperty: true })) {
      continue;
    }
    let grounds = [['rgb(255, 255, 255)', (color) => color]];
    const layers = [];
    for (let node = element; node !== null; node = node.parentElement) {
      layers.unshift(getComputedStyle(node));
    }
    for (const { backgroundColor, backgroundImage, opacity } of layers) {
      const stops = backgroundImage.match(/\b(?:rgba?|color|(?:ok)?(?:lab|lch))\([^()]*\)/g) ?? [];
      grounds = grounds.flatMap(([below, inView]) => {
        const plain = paint(below, backgroundColor);
        const onStops = stops.map((stop) => paint(plain, stop))
          .filter((color) => color !== paint(plain, hole));
        const faded = (color) => inView(paint(below, color, Number(opacity)));
        return [...new Set([plain, ...onStops])].map((ground) => [ground, faded]);
      });
    }
    for (const [behind, inView] of grounds) {
      const color = inView(paint(behind, layers.at(-1).color));
      const ground = inView(behind);
      const name = [element.localName, ...element.classList].join('.');
      pairs.set(`${color} ${ground}`, [`${name} "${text.slice(0, 30)}"`, color, ground]);
    }
  }
  return [...pairs.values()];
}"""

# Give the name of each control that looks the same with and without the focus. An open modal
# dialog holds the focus, so the controls below it do not count.
CONTROLS_WITH_NO_INDICATOR = """() => {
  const indicator = (element) => {
    const { boxShadow, outline, outlineStyle, outlineWidth } = getComputedStyle(element);
    return [outlineStyle === 'none' || outlineWidth === '0px' ? '' : outline, boxShadow].join();
  };
  const controls = [...(document.querySelector(':modal') ?? document).querySelectorAll('*')]
    .filter((element) => element.tabIndex >= 0 && element.checkVisibility());
  return controls.filter((control) => {
    document.activeElement.blur();
    const before = indicator(control);
    control.focus();
    return document.activeElement !== control || indicator(control) === before;
  }).map((control) => [control.localName, ...control.classList].join('.'));
}"""


@dataclass
class View:
    """One page in the browser, and each fault that the browser reported while the page loaded."""

    page: Page
    name: str
    width: int
    theme: str
    faults: list[str] = field(default_factory=list)

    def report(self, fault: str) -> str:
        return f"{self.name} at {self.width} px in the {self.theme} theme: {fault}"

    def add(self, fault: str) -> None:
        self.faults.append(self.report(fault))


def sideways_faults(view: View) -> list[str]:
    """Return a fault when the page or an open modal dialog is wider than its window."""
    boxes = view.page.evaluate(
        "() => [document.documentElement, ...document.querySelectorAll(':modal')]"
        ".map((element) => [element.localName, element.scrollWidth, element.clientWidth])"
    )
    return [
        view.report(f"{name} is {scroll} px wide in a window of {window} px")
        for name, scroll, window in boxes
        if scroll > window
    ]


def _luminance(color: str) -> float:
    """Return the relative luminance of WCAG 2.2 for a color `rgb(r, g, b)`."""
    shares = [int(value) / 255 for value in re.findall(r"\d+", color)]
    red, green, blue = (
        share / 12.92 if share <= 0.04045 else ((share + 0.055) / 1.055) ** 2.4 for share in shares
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(color: str, ground: str) -> float:
    """Return the contrast ratio of WCAG 2.2, from 1 to 21."""
    low, high = sorted((_luminance(color), _luminance(ground)))
    return (high + 0.05) / (low + 0.05)


def contrast_faults(view: View) -> list[str]:
    """Return a fault for each text pair below 4.5:1, and one when the page shows no text."""
    pairs = view.page.evaluate(TEXT_PAIRS)
    if not pairs:
        return [view.report("the page shows no text")]
    return [
        view.report(f"{element} has {color} on {ground}, {ratio:.2f}:1")
        for element, color, ground in pairs
        if (ratio := contrast_ratio(color, ground)) < MIN_CONTRAST
    ]


def focus_faults(view: View) -> list[str]:
    """Return a fault for each control that shows no change when it gets the keyboard focus."""
    # After a key, the browser shows the indicator of the keyboard for each focus of a script.
    view.page.keyboard.press("Tab")
    names = view.page.evaluate(CONTROLS_WITH_NO_INDICATOR)
    return [view.report(f"{name} shows no focus indicator") for name in names]


@pytest.fixture(scope="session")
def browser(
    launch_browser: Callable[[], Browser], pytestconfig: pytest.Config
) -> Iterator[Browser]:
    """Start the browser one time. Skip when the browser of Playwright is not installed.

    With --browser-channel, as in CI, a browser that is missing is an error and no skip.
    """
    try:
        browser = launch_browser()
    except Error as error:
        missing = "Executable doesn't exist" in error.message
        if pytestconfig.getoption("--browser-channel") or not missing:
            raise
        command = "uv run playwright install --with-deps chromium"
        pytest.skip(f"Chromium is not installed: run `{command}`")
    yield browser
    browser.close()


def _fixture_answer(url: SplitResult, empty: bool) -> dict | None:
    """Return the answer to each request that the app of the event stream does not get."""
    match url.hostname, url.path:
        case "example.com", "/api/stream/events":
            # The stream of the app does not end. This one ends, and the page waits for a day.
            return {"body": "retry: 86400000\n\n", "content_type": "text/event-stream"}
        case "photos.example.com", "/gallery/":
            # The integrity value of the page does not match the zoom script of the test.
            html = (GALLERY / "index.html").read_text(encoding="utf-8")
            return {"body": re.sub(r' integrity="[^"]+"', "", html), "content_type": "text/html"}
        case "photos.example.com", path if path.startswith("/gallery/"):
            return {"path": GALLERY / path.removeprefix("/gallery/")}
        case "photos.example.com", "/storage/tiles/accounts.json":
            return {"json": {"accounts": [] if empty else ["1"]}}
        case "photos.example.com", "/storage/tiles/sizes.json":
            return {"json": {}}
        case "photos.example.com", "/api/pixelfed/v1/accounts/1/statuses":
            return {"json": [] if "max_id" in url.query else POSTS}
        case "photos.example.com", path if path.startswith("/storage/"):
            return {"body": PHOTO, "content_type": "image/svg+xml"}
        case "cdnjs.cloudflare.com", path if path.endswith("/openseadragon.min.js"):
            # The script tag has `crossorigin`, so the answer needs the header.
            shared = {"Access-Control-Allow-Origin": "*"}
            return {"body": ZOOM_SCRIPT, "content_type": "text/javascript", "headers": shared}
    return None


@pytest.fixture
def open_view(
    main_with_env: Callable[..., ModuleType],
    new_context: Callable[..., BrowserContext],
    tmp_path: Path,
) -> Callable[..., View]:
    """Return a function that opens a view of VIEWS at a width in a theme."""

    def open_page(name: str, width: int = 400, theme: str = "light") -> View:
        empty = name.endswith("-empty")
        main = main_with_env(
            EVENT_DB_PATH=str(tmp_path / "events.db"), PIXELFED_URL="https://photos.example.com/"
        )
        # Playwright keeps an event loop in this thread, so the calls of the store use another one.
        with start_blocking_portal() as portal:
            portal.call(main.store.initialize)
            for item in [] if empty else ACTIVITIES:
                portal.call(main.store.save_activity, item)
        # With no `with` statement, the client does not run the lifespan, so no harvester starts.
        app = TestClient(main.app, base_url=EVENT_STREAM_URL)

        # The time zone is not UTC, so a page that shows a local time as UTC shows a wrong time.
        context = new_context(
            viewport={"width": width, "height": 800},
            color_scheme=theme,
            reduced_motion="reduce",
            timezone_id="Asia/Tokyo",
        )
        view = View(context.new_page(), name, width, theme)

        def answer(route: Route) -> None:
            url = urlsplit(route.request.url)
            if found := _fixture_answer(url, empty):
                route.fulfill(**found)
            elif url.hostname == "example.com":
                page = app.get(route.request.url)
                route.fulfill(status=page.status_code, headers=page.headers, body=page.content)
            else:
                view.add(f"no answer for {route.request.url}")
                route.abort()

        context.route("**/*", answer)
        view.page.on("pageerror", lambda error: view.add(f"page error {error}"))
        view.page.on(
            "console",
            lambda message: view.add(message.text) if message.type == "error" else None,
        )
        address, ready = VIEWS[name]
        view.page.goto(address)
        try:
            view.page.locator(ready).first.wait_for(timeout=LOAD_LIMIT_MS)
        except BrowserTimeout:
            view.add(f"{ready} does not show")
            pytest.fail("\n".join(view.faults))
        view.page.evaluate("() => document.fonts.ready.then(() => null)")
        return view

    return open_page


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("width", WIDTHS)
@pytest.mark.parametrize("name", VIEWS)
def test_page_is_readable(
    open_view: Callable[..., View], name: str, width: int, theme: str
) -> None:
    """A page loads with no error and no sideways scroll, and its text and focus are visible."""
    view = open_view(name, width, theme)

    faults = sideways_faults(view) + contrast_faults(view) + focus_faults(view)

    assert view.faults + faults == []


def _send(view: View, event: str, data: str = "") -> None:
    """Give the page an event of the stream of STREAM_SCRIPT."""
    view.page.evaluate(
        "([name, data]) => { stream.dispatchEvent(new MessageEvent(name, { data })); }",
        [event, data],
    )


@pytest.mark.parametrize("theme", THEMES)
def test_mark_follows_the_connection_of_the_stream(
    open_view: Callable[..., View], theme: str
) -> None:
    """The mark names each state of the connection, and the lost one gives the last reading in UTC."""
    view = open_view("timeline", theme=theme)
    mark = view.page.locator(".stream-section").get_by_role("status")
    view.page.add_init_script(STREAM_SCRIPT)
    view.page.clock.set_fixed_time("2026-12-01T22:30:00Z")

    view.page.reload()
    expect(view.page.locator(".activity-card")).to_have_count(len(ACTIVITIES))
    expect(mark).to_have_text("Connecting", use_inner_text=True)
    faults = contrast_faults(view)

    view.page.clock.set_fixed_time("2026-12-01T22:40:00Z")
    _send(view, "open")
    expect(mark).to_have_text("Live", use_inner_text=True)
    faults += contrast_faults(view)

    view.page.clock.set_fixed_time("2026-12-01T22:45:00Z")
    _send(view, "message", ACTIVITIES[0].model_dump_json())
    view.page.clock.set_fixed_time("2026-12-01T23:50:00Z")
    _send(view, "error")
    expect(mark).to_have_text("Not live, last reading 2026-12-01 22:45 UTC", use_inner_text=True)
    faults += contrast_faults(view)

    # The browser connects again by itself. Then the event `open` comes again.
    _send(view, "open")
    expect(mark).to_have_text("Live", use_inner_text=True)
    assert faults == []


def test_page_asks_again_for_a_stream_that_the_server_refused(
    open_view: Callable[..., View],
) -> None:
    """After an error status, such as during a deployment, the browser does not connect again."""
    view = open_view("timeline")
    view.page.route("**/api/stream/events", lambda route: route.fulfill(status=503))
    view.page.clock.install()
    view.page.reload()
    mark = view.page.locator(".stream-section").get_by_role("status")
    expect(mark).to_contain_text("Not live", use_inner_text=True)

    with view.page.expect_request("**/api/stream/events"):
        view.page.clock.fast_forward("01:00")


def test_mark_is_not_live_with_no_event_source(open_view: Callable[..., View]) -> None:
    """A browser with no EventSource gets the list one time, so the page never says that it is live."""
    view = open_view("timeline")
    mark = view.page.locator(".stream-section").get_by_role("status")
    view.page.add_init_script("delete globalThis.EventSource;")
    view.page.clock.set_fixed_time("2026-12-01T22:30:00Z")

    view.page.reload()

    expect(mark).to_have_text("Not live, last reading 2026-12-01 22:30 UTC", use_inner_text=True)


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("answer", [503, None], ids=["status-503", "no-answer"])
def test_timeline_says_that_its_first_load_failed(
    open_view: Callable[..., View], answer: int | None, theme: str
) -> None:
    """With no list, the page tells the fault and the next step, and it does not say "Loading"."""
    view = open_view("timeline", theme=theme)
    view.page.add_init_script(STREAM_SCRIPT)
    view.page.route(
        "**/api/activities?*",
        lambda route: route.fulfill(status=answer, json=[]) if answer else route.abort(),
    )

    view.page.reload()

    expect(view.page.get_by_role("alert")).to_contain_text("did not load")
    timeline = view.page.locator("#activityContainer").inner_text()
    assert "Loading" not in timeline
    assert "again" in timeline
    assert sideways_faults(view) + contrast_faults(view) == []


def test_a_failed_first_load_keeps_an_activity_of_the_stream(
    open_view: Callable[..., View],
) -> None:
    """An activity that the stream gave before the list failed stays on the page."""
    view = open_view("timeline")
    view.page.add_init_script(STREAM_SCRIPT)
    waiting: list[Route] = []
    view.page.route("**/api/activities?*", waiting.append)
    with view.page.expect_request("**/api/activities?*"):
        view.page.reload()

    expect(view.page.get_by_role("alert")).to_have_count(0)
    _send(view, "message", ACTIVITIES[0].model_dump_json())
    waiting[0].fulfill(status=503, json={})

    expect(view.page.get_by_role("alert")).to_contain_text("did not load")
    expect(view.page.locator(".activity-card")).to_have_count(1)


@pytest.mark.parametrize("name", ["gallery", "timeline", "note"])
def test_page_links_an_icon_of_its_own_origin(
    open_view: Callable[..., View], name: str
) -> None:
    """A page links one icon of its own origin, the icon answers with status 200, and no error."""
    view = open_view(name)

    icons = view.page.locator('link[rel="icon"]')
    assert icons.count() == 1
    href = icons.get_attribute("href")
    assert href is not None
    page = urlsplit(view.page.url)
    icon = urlsplit(urljoin(view.page.url, href))
    assert (icon.scheme, icon.netloc) == (page.scheme, page.netloc)
    status = view.page.evaluate(
        "(address) => fetch(address).then((response) => response.status)", icon.geturl()
    )
    assert status == 200
    assert view.faults == []


@pytest.mark.parametrize(
    ("name", "reported"),
    [
        ("gallery", "gallery, /gallery/"),
        ("timeline", "timeline, /"),
        ("note", "note, /notes/note-1"),
    ],
)
def test_report_link_names_the_page_and_not_its_host(
    open_view: Callable[..., View], name: str, reported: str
) -> None:
    """The host of these pages is private, and an issue of this repository is public."""
    view = open_view(name)

    links = view.page.get_by_role("link", name="Report a mistake")
    assert reported_pages([link.get_attribute("href") for link in links.all()]) == [reported]


def test_sideways_check_finds_a_wide_element(open_view: Callable[..., View]) -> None:
    """An element that is wider than the window is a fault with the page, the width and the theme."""
    view = open_view("gallery", 400, "dark")
    view.page.evaluate(
        "() => document.body.insertAdjacentHTML('beforeend', '<p style=\"width: 2000px\">wide</p>')"
    )

    assert sideways_faults(view) == [
        "gallery at 400 px in the dark theme: html is 2000 px wide in a window of 400 px"
    ]


@pytest.mark.parametrize(
    ("style", "fault"),
    [
        ("color: #777777; background: #ffffff", "rgb(119, 119, 119) on rgb(255, 255, 255), 4.48:1"),
        ("color: #767676; background: #ffffff", None),
        (
            "color: #767676; background: linear-gradient(#ffffff, #eeeeee)",
            "rgb(118, 118, 118) on rgb(238, 238, 238), 3.91:1",
        ),
        ("color: #676767; background: linear-gradient(#ffffff, var(--color-hole))", None),
        (
            "color: #000000; background: #ffffff; opacity: 0.5",
            "rgb(127, 127, 127) on rgb(255, 255, 255), 4.00:1",
        ),
        (
            "color: #ffffff; background: #000000; opacity: 0.5",
            "rgb(255, 255, 255) on rgb(127, 127, 127), 4.00:1",
        ),
    ],
    ids=["grey", "limit", "gradient", "feed-hole", "opacity", "opacity-of-ground"],
)
def test_contrast_check_finds_a_low_text_pair(
    open_view: Callable[..., View], style: str, fault: str | None
) -> None:
    """A pair below 4.5:1 is a fault with its element, its two colors and its ratio."""
    view = open_view("gallery")
    view.page.evaluate(
        "(style) => document.body.insertAdjacentHTML('beforeend', `<p style=\"${style}\">Low</p>`)",
        style,
    )

    expected = [f'gallery at 400 px in the light theme: p "Low" has {fault}'] if fault else []
    assert contrast_faults(view) == expected


@pytest.mark.parametrize("style", ["outline: none", "outline: 0 solid", "outline: 2px solid red"])
def test_focus_check_finds_a_control_with_no_indicator(
    open_view: Callable[..., View], style: str
) -> None:
    """A control that looks the same with the focus is a fault with its element and the theme."""
    view = open_view("note", theme="dark")
    view.page.evaluate("(style) => { document.querySelector('a').style = style; }", style)

    button = "a.phosphor-button.phosphor-button--ghost"
    assert focus_faults(view) == [
        f"note at 400 px in the dark theme: {button} shows no focus indicator"
    ]


def test_a_request_with_no_answer_is_a_fault(open_view: Callable[..., View]) -> None:
    """A request to another origin that the test does not know is a fault with its address."""
    view = open_view("gallery")
    address = "https://unknown.example.net/pixel.png"
    with view.page.expect_event("requestfailed"):
        view.page.evaluate("(address) => { new Image().src = address; }", address)

    assert view.faults[0] == f"gallery at 400 px in the light theme: no answer for {address}"


def test_an_error_that_stops_a_page_is_a_fault(
    open_view: Callable[..., View], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A page that does not show its data fails with each error of the page, after a short wait."""
    monkeypatch.setitem(globals(), "ZOOM_SCRIPT", "throw new Error('broken on purpose');")
    monkeypatch.setitem(globals(), "LOAD_LIMIT_MS", 500)
    monkeypatch.setitem(VIEWS, "gallery", (GALLERY_URL, "#none"))

    with pytest.raises(pytest.fail.Exception) as failure:
        open_view("gallery")

    place = "gallery at 400 px in the light theme"
    assert failure.value.msg == f"{place}: page error broken on purpose\n{place}: #none does not show"

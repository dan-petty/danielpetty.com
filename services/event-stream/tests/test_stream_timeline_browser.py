"""Browser tests for the timeline page of issue #457.

Each test answers the requests under `https://example.com` itself: the page and its static files
come from the app with an empty store, and the route handlers give `/api/activities` and
`/api/stream/events`. No request leaves the browser.
"""

import json
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from urllib.parse import urlsplit

import pytest
from fastapi.testclient import TestClient
from playwright.sync_api import Browser, BrowserContext, Error, Page, Route, expect

EVENT_STREAM_URL = "https://example.com"
# The time in which the page shows its data. A page with a broken script never does.
LOAD_LIMIT_MS = 10_000


def _item(item_id: str, published_at: str) -> dict:
    """Return an activity item of the store."""
    return {
        "id": item_id,
        "source": "note",
        "source_id": item_id,
        "title": f"Activity {item_id}",
        "content": f"Content of {item_id}",
        "url": f"https://example.com/notes/{item_id}",
        "published_at": published_at,
        "tags": ["note"],
    }


def _stream_headers() -> dict[str, str]:
    return {"Cache-Control": "no-store"}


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


@pytest.fixture
def open_timeline(
    new_context: Callable[..., BrowserContext],
    main_with_env: Callable[..., ModuleType],
    tmp_path: Path,
) -> Callable[..., Page]:
    """Return a function that opens the timeline page with the given route answers."""

    def open_page(
        answer_activities: Callable[[Route], None],
        answer_stream: Callable[[Route], None],
        install_clock: bool = False,
        init_script: str | None = None,
    ) -> Page:
        main = main_with_env(EVENT_DB_PATH=str(tmp_path / "events.db"))
        # With no `with` statement, the client does not run the lifespan, so no harvester starts.
        app = TestClient(main.app, base_url=EVENT_STREAM_URL)
        context = new_context(viewport={"width": 800, "height": 800})
        page = context.new_page()

        def answer(route: Route) -> None:
            url = urlsplit(route.request.url)
            if url.path == "/api/activities":
                answer_activities(route)
            elif url.path == "/api/stream/events":
                answer_stream(route)
            elif url.hostname == "example.com":
                response = app.get(route.request.url)
                route.fulfill(
                    status=response.status_code, headers=response.headers, body=response.content
                )
            else:
                # The fonts of the page take no part in these tests.
                content_type = "text/css" if url.path.endswith(".css") else "text/plain"
                route.fulfill(status=200, body="", content_type=content_type)

        context.route("**/*", answer)
        if install_clock:
            page.clock.install()
        if init_script:
            page.add_init_script(init_script)
        page.goto(f"{EVENT_STREAM_URL}/")
        return page

    return open_page


def _card_ids(page: Page) -> list[str]:
    """Return the id of each card of the timeline in its order."""
    return page.locator(".activity-card").evaluate_all(
        "cards => cards.map((card) => card.id)"
    )


def test_a_late_list_keeps_the_card_of_the_stream(
    open_timeline: Callable[..., Page],
) -> None:
    """An answer of the list that was read before a stream item does not remove its card."""
    held: list[Route] = []
    stream_item = _item("stream-1", "2026-12-02T12:00:00+00:00")
    list_item = _item("list-1", "2026-12-01T12:00:00+00:00")

    def answer_activities(route: Route) -> None:
        held.append(route)

    def answer_stream(route: Route) -> None:
        body = f"retry: 86400000\n\ndata: {json.dumps(stream_item)}\n\n"
        route.fulfill(
            status=200,
            headers=_stream_headers(),
            body=body,
            content_type="text/event-stream",
        )

    page = open_timeline(answer_activities, answer_stream)
    page.locator("#card-stream-1").wait_for(timeout=LOAD_LIMIT_MS)
    assert held, "the page did not ask for the list"
    for route in held:
        route.fulfill(status=200, json=[list_item])
    page.locator("#card-list-1").wait_for(timeout=LOAD_LIMIT_MS)

    ids = _card_ids(page)
    assert ids.count("card-stream-1") == 1
    assert ids.count("card-list-1") == 1
    assert len(ids) == len(set(ids))


def test_a_reconnection_shows_the_activity_of_the_gap(
    open_timeline: Callable[..., Page],
) -> None:
    """The list loads again when the stream opens again, and puts the gap item in order."""
    older = _item("older", "2026-12-01T12:00:00+00:00")
    gap = _item("gap", "2026-12-03T12:00:00+00:00")
    stream_requests = 0
    reconnected = False

    def answer_activities(route: Route) -> None:
        items = [gap, older] if reconnected else [older]
        route.fulfill(status=200, json=items)

    def answer_stream(route: Route) -> None:
        nonlocal stream_requests, reconnected
        stream_requests += 1
        if stream_requests == 1:
            # The stream ends, so the browser connects again after 50 ms.
            body = "retry: 50\n\n"
        else:
            reconnected = True
            body = "retry: 86400000\n\n"
        route.fulfill(
            status=200,
            headers=_stream_headers(),
            body=body,
            content_type="text/event-stream",
        )

    page = open_timeline(answer_activities, answer_stream)
    page.locator("#card-gap").wait_for(timeout=LOAD_LIMIT_MS)
    page.locator("#card-older").wait_for(timeout=LOAD_LIMIT_MS)

    assert _card_ids(page) == ["card-gap", "card-older"]


def test_no_event_for_three_ping_intervals_expires_the_live_mark(
    open_timeline: Callable[..., Page],
) -> None:
    """With no stream event for 45 s, the mark goes from Live to Not live."""

    def answer_activities(route: Route) -> None:
        route.fulfill(status=200, json=[])

    def answer_stream(route: Route) -> None:
        route.fulfill(
            status=200,
            headers=_stream_headers(),
            body="retry: 86400000\n\n",
            content_type="text/event-stream",
        )

    page = open_timeline(answer_activities, answer_stream, install_clock=True)
    expect(page.locator("#liveText")).to_have_text("Live", timeout=LOAD_LIMIT_MS)
    page.clock.fast_forward(45000)

    expect(page.locator("#liveText")).to_have_text("Not live", timeout=LOAD_LIMIT_MS)


def test_a_named_ping_keeps_the_mark_live(
    open_timeline: Callable[..., Page],
) -> None:
    """A named ping resets the 45 s limit of the mark.

    The route body holds the whole answer at the time of the open, so this test dispatches the
    named ping on the EventSource itself, at 40 s after the open. A ping that arrives with the
    open does not show that the ping restarts the timer.
    """
    # Keep the EventSource that the page creates, so the test can dispatch a named ping on it.
    keep_source = """
    const NativeEventSource = window.EventSource;
    window.EventSource = function (...args) {
      const source = new NativeEventSource(...args);
      window.__eventSource = source;
      return source;
    };
    window.EventSource.prototype = NativeEventSource.prototype;
    window.EventSource.CONNECTING = NativeEventSource.CONNECTING;
    window.EventSource.OPEN = NativeEventSource.OPEN;
    window.EventSource.CLOSED = NativeEventSource.CLOSED;
    """

    def answer_activities(route: Route) -> None:
        route.fulfill(status=200, json=[])

    def answer_stream(route: Route) -> None:
        route.fulfill(
            status=200,
            headers=_stream_headers(),
            body="retry: 86400000\n\n",
            content_type="text/event-stream",
        )

    page = open_timeline(
        answer_activities, answer_stream, install_clock=True, init_script=keep_source
    )
    expect(page.locator("#liveText")).to_have_text("Live", timeout=LOAD_LIMIT_MS)
    page.clock.fast_forward(40000)
    expect(page.locator("#liveText")).to_have_text("Live", timeout=LOAD_LIMIT_MS)

    page.evaluate("window.__eventSource.dispatchEvent(new Event('ping'))")
    # Without the ping, the timer of the open expires at 45 s and this advance goes past it.
    page.clock.fast_forward(40000)
    expect(page.locator("#liveText")).to_have_text("Live", timeout=LOAD_LIMIT_MS)
    page.clock.fast_forward(6000)

    expect(page.locator("#liveText")).to_have_text("Not live", timeout=LOAD_LIMIT_MS)


def test_a_stream_request_that_fails_still_shows_the_list(
    open_timeline: Callable[..., Page],
) -> None:
    """The page shows the list and the mark Not live when the stream does not open."""
    item = _item("list-1", "2026-12-01T12:00:00+00:00")

    def answer_activities(route: Route) -> None:
        route.fulfill(status=200, json=[item])

    def answer_stream(route: Route) -> None:
        route.fulfill(status=503, body="")

    page = open_timeline(answer_activities, answer_stream)

    expect(page.locator("#card-list-1")).to_be_visible(timeout=LOAD_LIMIT_MS)
    expect(page.locator("#liveText")).to_have_text("Not live", timeout=LOAD_LIMIT_MS)

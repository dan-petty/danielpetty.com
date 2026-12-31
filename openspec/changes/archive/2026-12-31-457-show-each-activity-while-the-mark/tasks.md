# Tasks

## 1. The keep-alive as an event named ping

Kind: behavior.

- [x] 1.1 Replace `test_idle_stream_receives_ping_comment_within_20_seconds` in
  `services/event-stream/tests/test_probes_and_stream.py` with a test of the named ping: set
  `main.STREAM_PING_SECONDS` to `0.2` with `monkeypatch`, open `/api/stream/events` through the
  `server_url` fixture, read the lines of the response, and assert that a frame holds the line
  `event: ping` and a `data` line that is not empty, in less than 20 s, and that no line of that
  frame is a comment alone. The test fails while the service sends the comment.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_probes_and_stream.py`
- [x] 1.2 Give `EventSourceResponse` in `stream_events` of `services/event-stream/src/main.py` a
  `ping_message_factory` that returns `ServerSentEvent(event="ping", data='{"type":"ping"}')`, and
  import `ServerSentEvent` from `sse_starlette.event`. Say "event named `ping`" in the docstring of
  `stream_events` and in the comment of `STREAM_PING_SECONDS`, in place of the comment line.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_probes_and_stream.py`

## 2. The list, the cards and the mark of the timeline

Kind: behavior.

- [x] 2.1 Write `services/event-stream/tests/test_stream_timeline_browser.py` with a test for each
  state of #457 and one for a stream request that fails, and no request to another origin than the
  app. The file answers the requests under `https://example.com` itself, as the route handler of
  `tests/test_pages_browser.py` does: the page and its `/static/` files come from
  `TestClient(main.app)` with an empty store, and `/api/activities` and `/api/stream/events` get
  bodies that the test holds in its handler. Give each `activity-card` an id `card-<id>` and check
  that no id appears twice on the page.
  - State 1: hold the route of `/api/activities`; answer `/api/stream/events` with a frame of one
    item event and `retry: 86400000`; wait for the card of that item; then answer the held list,
    which does not hold that item; assert one card of that item.
  - State 2: answer the first `/api/activities` with one item and the next with that item and one
    more; answer the first stream with a body that holds only `retry: 50` and ends, so the browser
    opens the stream again, and the second stream with `retry: 86400000`; assert one card of the
    item of the gap, and that it is before the older card.
  - State 3: call `page.clock.install()` before the navigation. With a stream body of
    `retry: 86400000` and no event, wait for the mark `Live`, then `page.clock.fast_forward(45000)`
    and assert the mark `Not live`. In a second page, with a stream body of `retry: 86400000` and
    one frame `event: ping` with `data: {"type":"ping"}`, wait for `Live`, then
    `fast_forward(40000)` and assert `Live`, then `fast_forward(6000)` and assert `Not live`.
  - Failed stream: answer `/api/stream/events` with a failure, and assert that the page shows the
    card of `/api/activities` and the mark `Not live`.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_stream_timeline_browser.py`
- [x] 2.2 Change `services/event-stream/src/static/app.js`:
  - Hold the indicator `#liveIndicator` and its text `#liveText`, and `PING_SECONDS = 15` and
    `LIVE_TIMEOUT_MS = 3 * PING_SECONDS * 1000`. Add a function that sets the text to `Live` or
    `Not live` and the attribute `data-state` to `live` or `not-live`, and one watchdog that calls
    it with `Live` and restarts a timer of `LIVE_TIMEOUT_MS` that calls it with `Not live`. Call
    the watchdog on `open`, on the named event `ping`, and at the start of the item handler of
    `onmessage`; set the mark to `Not live` on `error` when `readyState` is `CLOSED`.
  - Keep the call of `loadActivities` at the end of the file, and add a call of `loadActivities`
    in the `open` listener of the `EventSource`. The merge by id prevents a double card.
  - Merge in place: `loadActivities` adds the card of each item whose `card-${item.id}` is not in
    the container at the position that its published time gives: before the first card with an
    earlier `time.dateTime`, or at the end when there is none. The item handler keeps
    `container.prepend(renderCard(item))`. Each addition removes each child of the container that
    has no class `activity-card`, so the loading panel and the notice go when a card arrives. When
    the answer of the list is empty and the container holds no `.activity-card`, show
    `renderEmptyNotice()` once. No call of `container.replaceChildren` stays.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_stream_timeline_browser.py`
- [x] 2.3 Change `services/event-stream/src/templates/index.html` and
  `services/event-stream/src/static/style.css`: give the element `.live-indicator` the id
  `liveIndicator`, put its text in a span with the id `liveText` and the text `Not live`, and give
  the mark of the state `not-live` the color `var(--color-fg-muted)` for its text and its
  `.pulse-dot`. Take each color from a variable of the design base and declare none in `style.css`.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_stream_timeline_browser.py tests/test_pages_browser.py tests/test_design_base.py`
- [x] 2.4 Run the whole suite and the linter.
  - Verification: `$ make test`
  - Verification: `$ make lint`

## 3. Documents

Kind: documents.

- [x] 3.1 Replace the bullet "Ping" of the section "Server-Sent Events Stream
  (`/api/stream/events`)" of `ARCHITECTURE.md` with the event named `ping`, its data and the
  125 s limit of the edge proxy. Add a bullet of the same section on what the timeline page does
  when the stream opens: it loads `/api/activities` again, merges the cards by id, and sets the
  mark to `Live` while a stream event came within three ping intervals and to `Not live` when none
  came.
  - Verification: `$ grep -n 'event named `ping`' ARCHITECTURE.md`

## Workflow follow-up

- Pending a person: the merge of the pull request, because only a person merges a pull request
  outside homelab.

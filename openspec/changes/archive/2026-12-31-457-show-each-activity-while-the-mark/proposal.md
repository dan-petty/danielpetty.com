# Proposal: show each activity while the mark says live

## Why

The timeline page of the event stream can lose a card that the stream already showed, can miss each
activity that the store got while the connection was down, and can say that the stream is live when
no byte came for 90 s (#457). A visitor who reads the page then sees the wrong list while its mark
says the opposite. Three of the faults are in `services/event-stream/src/static/app.js` and the
fourth is in the keep-alive of `/api/stream/events`.

## What Changes

- The timeline page loads `/api/activities` on each `open` event of its `EventSource`: the first
  open and each reconnection.
- The page merges the cards of the list and of the stream by activity id. A card whose id
  `card-<id>` is already in the page stays as it is, and the page no longer replaces the whole
  container with the answer of the list.
- The mark beside the title of the stream reads `Live` while a stream event came within three ping
  intervals, and `Not live` when none came. Today the template writes the fixed text "Realtime" and
  no script changes it.
- `/api/stream/events` sends its keep-alive as an SSE event named `ping` with a JSON `data` field
  each `STREAM_PING_SECONDS`, in place of the SSE comment.

## Capabilities

### New Capabilities

- `event-stream-sse`: what a client of the Server-Sent Events endpoint `/api/stream/events` gets:
  the names of its events and its keep-alive.

### Modified Capabilities

- `event-stream-page`: the timeline page reloads and merges its cards on each stream open, and shows
  the state of the stream beside the stream title.

## Impact

- `services/event-stream/src/static/app.js`: the list load, the card merge and the mark.
- `services/event-stream/src/templates/index.html` and `services/event-stream/src/static/style.css`:
  the mark holds the text in a span with an id, and has a look for the state not live.
- `services/event-stream/src/main.py`: the ping of `stream_events`.
- Tests: a new browser test file `services/event-stream/tests/test_stream_timeline_browser.py`, and
  the ping test of `services/event-stream/tests/test_probes_and_stream.py`, which the change
  replaces.
- `ARCHITECTURE.md`: the bullet "Ping" of the section "Server-Sent Events Stream
  (`/api/stream/events`)", and a bullet on what the timeline page does when the stream opens.
- No route, setting, response header or dependency changes. The change fits one pull request.

## Feasibility

The premise holds against the code of this tree and against the installed library:

- `services/event-stream/src/static/app.js` lines 103-115: `loadActivities` ends in
  `container.replaceChildren(...data.map(renderCard))`, so the answer of the list removes every card
  that the stream added while the request was open. Line 132 calls it one time, at page start.
- `app.js` lines 117-130: `new EventSource('/api/stream/events')` sets only `onmessage`. There is no
  `open` listener, no listener for a named event and no code for the mark.
- `services/event-stream/src/templates/index.html` lines 56-59: the mark is the fixed text
  "Realtime" in `.live-indicator`, with no id and no state.
- `services/event-stream/src/main.py` lines 330-335: `EventSourceResponse(..., ping=STREAM_PING_SECONDS)`
  with no `ping_message_factory`, so the keep-alive is the SSE comment `: ping - <time>` that
  sse-starlette writes; a browser script cannot observe it.
- sse-starlette 5.0.1 (`uv run python -c "import inspect, sse_starlette.sse as s;
  print(inspect.signature(s.EventSourceResponse.__init__))"`) has `ping_message_factory:
  Callable[[], ServerSentEvent]`, and its ping task sends that event. A run of
  `EventSourceResponse(..., ping=0.2, ping_message_factory=lambda: ServerSentEvent(event="ping",
  data='{"type":"ping"}'))` wrote `event: ping\r\ndata: {"type":"ping"}\r\n\r\n`.
- The HTML standard of Server-Sent Events drops an event whose data buffer is empty before it
  dispatches it (`ServerSentEvent(event="ping").encode()` gives `event: ping\r\n\r\n`), so the ping
  carries a `data` field.
- Playwright in the dev group has `Page.clock` (`install`, `fast_forward`), so the browser test of
  the mark can run with a set clock and no wait of 45 s. The browser tests need no network: the
  page, its style sheets and its script come from the app through `TestClient`, and the route
  handler gives the list and the stream.

**Premise verdict:** holds

## Existing Tool Considered

The alternatives check in the body of #457 records the verdict `none` and the tool `none found`:
searches for SSE heartbeat and reconnect libraries found only general guidance and
`heartbeatjs`, which keeps a connection alive and does not reload a list, merge cards or set a mark
by a named ping. The change builds the work with the `EventSource` of the browser and the
`ping_message_factory` of sse-starlette that the service already uses. The cost is about 60 lines
of app code: about 10,000 tokens to build, keep and fix it, and less than 1 hour of elapsed time.

The change deletes the internal code:

- `container.replaceChildren(...data.map(renderCard))` in `loadActivities` of `app.js`, and the
  notice-only branch beside it.
- `test_idle_stream_receives_ping_comment_within_20_seconds` in
  `services/event-stream/tests/test_probes_and_stream.py`, replaced by a test of the named ping
  event.

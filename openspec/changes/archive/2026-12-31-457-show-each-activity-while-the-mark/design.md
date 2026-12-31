# Design

## Decisions

- **The ping is an SSE event named `ping` with a data field.** `stream_events` passes
  `ping_message_factory=lambda: ServerSentEvent(event="ping", data='{"type":"ping"}')` to
  `EventSourceResponse` of sse-starlette 5.0.1. The data field is required: the Server-Sent Events
  parser of a browser returns before it dispatches an event whose data buffer is empty. The data
  follows the shape of the init event, so a reader of the raw stream sees the same `{"type": ...}`
  form.
- **One keep-alive, with no comment.** A named event sends bytes, so it does what the comment did
  for the 125 s limit of the edge proxy. The comment would add a second format with no reader.
  `ARCHITECTURE.md` and the docstring of `stream_events` say "event named `ping`" and not "comment".
- **The ping test sets `STREAM_PING_SECONDS` to a short value.** `stream_events` reads the constant
  when a request arrives, so a monkeypatch of `main.STREAM_PING_SECONDS` shortens the interval of
  the test server that `server_url` starts. The test keeps a limit of 20 s as before, and the
  short interval makes it finish in about a second.
- **The list loads at page start and on each `open`.** `app.js` keeps the call of `loadActivities`
  at the end of the file and adds a call in the `open` listener. The first `open` therefore loads
  the list a second time, and the merge by id keeps the page free of a double card. The call at
  page start makes the page show the list also when the stream request fails or the browser has no
  `EventSource`; the mark is then `Not live`. Each later `open` after a reconnection covers the
  gap.
- **The page merges cards by id.** `loadActivities` adds the card of each item of the list whose
  `card-<id>` is not in the page, and the stream handler adds the card of each item whose
  `card-<id>` is not in the page. The card of a list item goes at the position that its published
  time gives: before the first card in the container with an earlier `time.dateTime`, or at the end
  when there is none. The card of a stream event goes at the top, because the stream is the newest
  activity. A card is built by `renderCard`, so no item is rendered twice.
- **A card hides the placeholder of the container.** The container holds the loading panel, the
  notice of a failed load and the notice `renderEmptyNotice`. A card hides the loading panel and
  removes the empty notice. A list that loads also hides the notice of a failed load. When the list
  is empty and the container holds no card, the page shows the empty notice, one time.
- **One watchdog of 45 s.** `app.js` holds `PING_SECONDS = 15` and `LIVE_TIMEOUT_MS = 3 *
  PING_SECONDS * 1000`. Each stream event (`open`, a named `ping`, an item event) sets the mark to
  `Live` and restarts the timer; when the timer fires the mark goes to `Not live`. The `error`
  event of `EventSource` sets the mark to `Not live` at once, as the change of #453 decided, also
  when the browser connects again by itself. No test compares the 15 s of the page with the constant of
  the service: the browser test asserts the 45 s limit that the issue states, and the SSE test
  asserts that the service sends the named event.
- **The mark is the one of #453.** `index.html` holds the three marks `Connecting`, `Live` and
  `Not live` of the change of #453, each with a word and a shape, and `app.js` shows one of them.
  This change adds no mark and no style: it adds the 45 s timer and the named `ping`.

## Rejected alternatives

- **The SSE comment as the mark of a live connection** (the code as it is): a browser script cannot
  observe a comment, so a dead network path keeps the mark as it is. Rejected.
- **A ping with no data field** (`ServerSentEvent(event="ping")`): its frame is
  `event: ping\r\n\r\n`, and the SSE parser of the browser drops it before dispatch, so no `ping`
  listener ever runs. Rejected.
- **`container.replaceChildren(...data.map(renderCard))` on each load of the list**: a list that
  was read before an activity was stored removes the card of that activity when its answer comes
  after the event of the stream. Rejected.
- **A load of the list at page start only**: the page misses each activity stored while the
  connection was down. Rejected.
- **The `error` event of `EventSource` alone as the way to leave `Live`**: a network path that
  holds every byte open fires no error, so the mark stays `Live` for 90 s and more. Rejected.
- **The service telling the page the ping interval in the init event**: the data of the init event
  is `{"type":"init"}` in `ARCHITECTURE.md` and in three tests of `tests/test_probes_and_stream.py`,
  and the interval of the page is the same 15 s as the default of the service. Rejected as a wider
  change for no gain.

## Open questions

- PR #461 is open for #453 and changes `app.js`, `index.html` and the style sheet of the timeline,
  where it gives the mark a word and a shape of the design base. The two changes touch the same
  lines of the mark. This change keeps its edits to the smallest set of lines and gives the mark
  the two words of #457; the change that merges second reads the text of the first.
- The issue names the mark "Live" and "Not live", and the template of this tree says "Realtime".
  This change writes the two words of the issue, and keeps the class `live-indicator` and the
  element `pulse-dot`, which the style sheet owns.

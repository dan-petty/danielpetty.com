# event-stream-page Specification

## Purpose

The look of the pages that the event stream serves to a visitor: the timeline page `/` and the page of a note `/notes/<id>`. It covers where their styles come from, their colors in a light and a dark form, and what a visitor sees in a narrow window and in a wide window.

## Requirements

### Requirement: The event stream style sheet reads the variables of the design base
The style sheet `style.css` SHALL take each color, font, length and time from a variable of the design base. It SHALL declare no variable, and it SHALL give no rule to a `phosphor-` class.

#### Scenario: No literal value in the event stream style sheet
- **WHEN** a test parses `services/event-stream/src/static/style.css`
- **THEN** each color, font, length and time is a variable that the token files of the design base declare
- **AND** the style sheet declares no variable, and no selector names a `phosphor-` class

### Requirement: The event stream pages load the design base and use its components
The timeline page and the note page SHALL load the six CSS files of the design base from `/static/design/`, in their order, before `style.css`. They SHALL load no style sheet and no font from another origin. The pages SHALL mark the menu bar, the section rule, the screen panel and the buttons with classes of the design base, and `app.js` SHALL give each activity the class of a card.

#### Scenario: The links and the classes of the event stream pages
- **WHEN** a test reads `services/event-stream/src/templates/index.html`, `services/event-stream/src/templates/note.html` and `services/event-stream/src/static/app.js`
- **THEN** each page links `fonts.css`, `tokens-base.css`, `tokens-light.css`, `tokens-dark.css`, `tokens-dark-explicit.css` and `phosphor.css` of `/static/design/` in this order before `/static/style.css`, and no style sheet from another origin
- **AND** the timeline page has the classes `phosphor-menu`, `phosphor-rule`, `phosphor-screen` and `phosphor-button-88x31`, the note page has `phosphor-screen` and `phosphor-button`, the script has `phosphor-card`, and `phosphor.css` defines each `phosphor-` class that they use

#### Scenario: Both page sets hold one version of the design base
- **WHEN** a test compares each of the six CSS files of `services/event-stream/src/static/design/` with the file of the same name in `k8s/pixelfed/gallery/site/`
- **THEN** the two files are equal
- **AND** each address in `fonts.css` is a font file of the same copy

#### Scenario: No page asks another origin for a font
- **WHEN** a browser opens the timeline page and the page of a note, and no fixture answers a request to an origin of Google Fonts
- **THEN** the page loads with no error and with no such request

### Requirement: Each static address of the event stream pages has a version
Each `/static` address of the timeline page and of the note page SHALL have a query `v=<version>` whose value the service computes from the content of `services/event-stream/src/static`, with no hand-set number. All the addresses of one render SHALL carry the version of the static files in that deploy.

#### Scenario: The version in the static addresses
- **WHEN** a test renders the timeline page and the note page and reads each style sheet address and each script address
- **THEN** each address that starts with `/static/` has a query `v` equal to the computed static version
- **AND** all the addresses have the same version

#### Scenario: Static link version follows static content
- **WHEN** a test computes the static version of the files under `services/event-stream/src/static`, changes one file in a temporary copy of that directory, and computes the version again
- **THEN** the two versions differ
- **AND** each `/static` link of the rendered timeline page and note page has `v` equal to the computed version

#### Scenario: A changed static file changes the link address
- **WHEN** the content of a file under `services/event-stream/src/static` changes between deploys
- **THEN** the address of each `/static` link in the rendered templates changes, with no person step

### Requirement: Text contrast on the event stream pages
Each text color of the timeline page and of the note page SHALL have a contrast of 4.5:1 or more on its ground, in the light form and in the dark form. The pages SHALL follow the color setting of the visitor.

#### Scenario: The contrast of each text pair in a browser
- **WHEN** a browser with the light color setting, and then with the dark color setting, opens the timeline page and the page of a note
- **THEN** each text color has a contrast of 4.5:1 or more on its ground, also on a band of a screen panel
- **AND** the proof is a check in a browser, with no test that reads a value of the style sheet

### Requirement: No sideways scroll on the event stream pages
The timeline page and the note page SHALL have no horizontal scroll at a window width of 400 px and of 1280 px, in the light form and in the dark form.

#### Scenario: The width of the event stream pages in a browser
- **WHEN** a browser opens the timeline page and the page of a note at a width of 400 px and of 1280 px, with the light color setting and with the dark color setting
- **THEN** the scroll width of the document is not more than the width of the window
- **AND** the proof is a check in a browser

### Requirement: The handle badge is a keyboard button
The event stream timeline handle badge SHALL be a native `button` with `type="button"` that copies the ActivityPub handle on click, Enter and Space.

#### Scenario: Keyboard activation of the handle badge
- **WHEN** a test reads `services/event-stream/src/templates/index.html` and `services/event-stream/src/static/app.js`
- **THEN** the element with id `handleBadge` is a `button` with `type="button"` and `app.js` binds the copy action to its `click` event
- **AND** the browser activates that click event on Enter and Space because the element is a native button

### Requirement: Static responses have a cache policy
The event stream service SHALL send `Cache-Control: public, max-age=31536000, immutable` on every successful or not-modified response (status `200`, `206`, or `304`) for a file under `/static/`, and SHALL NOT send that header on error responses (`4xx`/`5xx`) or non-`/static/` paths.

#### Scenario: A static file response carries the cache policy
- **WHEN** a test sends GET requests for `/static/style.css` and `/static/app.js` through the ASGI app
- **THEN** each response has status 200 and the header `Cache-Control: public, max-age=31536000, immutable`

#### Scenario: Error and non-static responses do not receive the immutable cache header
- **WHEN** a test sends GET requests for `/static/missing.css`, `/`, and `/staticfoo` through the ASGI app
- **THEN** none of those responses carries `Cache-Control: public, max-age=31536000, immutable`

### Requirement: The documentation states the static cache policy
`README.md` and `services/event-stream/README.md` SHALL state that `/static` responses carry `Cache-Control: public, max-age=31536000, immutable`, and neither SHALL state that `/static` sets no `Cache-Control`.

#### Scenario: The documentation states the cache policy
- **WHEN** a test reads `README.md` and `services/event-stream/README.md`
- **THEN** both state `Cache-Control: public, max-age=31536000, immutable` for `/static`
- **AND** neither says that `/static` sets no `Cache-Control`

### Requirement: An unversioned static link fails the test suite
The event stream test suite SHALL fail when a template links a `/static` file without a `v` query that matches the computed static version, and the failure SHALL name the template and the link.

#### Scenario: A template links a static file without a version
- **WHEN** a template contains a link to `/static/style.css` with no `v` query and the template link test runs
- **THEN** the test fails and names the template and the link

### Requirement: The timeline page loads the list on each stream open and merges the cards by id
The timeline page SHALL load `/api/activities` at page start and each time its `EventSource` fires
`open`, for the first open and for each reconnection. It SHALL merge the cards of the list with the
cards of the stream by activity id: it SHALL keep a card whose id is `card-<id>` as it is, SHALL
show no id twice, and SHALL NOT replace the whole container with the answer of the list.

#### Scenario: A late list keeps a card of the stream
- **WHEN** the browser test holds the answer of `/api/activities`, gives the stream one event of an
  activity, waits for its card, and then gives the held list, which does not hold that activity
- **THEN** the page holds exactly one card with the id `card-<id>` of that activity
- **AND** no id of a card of the page appears twice

#### Scenario: A card of the list and of the stream is one card
- **WHEN** the stream sends an event of an activity that the answer of `/api/activities` also holds
- **THEN** the page holds exactly one card with the id `card-<id>` of that activity

### Requirement: The timeline page places a list card by its published time
The timeline page SHALL put a card of the list at the position that its published time gives:
before the first card with an earlier `time.dateTime`, or at the end when there is none. It SHALL
show the list also when the stream does not open, with the mark `Not live`.

#### Scenario: A list card goes before an older card
- **WHEN** the page holds the card of an older activity and the list gives a newer activity
- **THEN** the card of the newer activity is before the card of the older activity

#### Scenario: The stream does not open
- **WHEN** the answer of `/api/stream/events` fails, so the stream does not open
- **THEN** the page holds the cards of `/api/activities`
- **AND** the mark reads `Not live`

### Requirement: The timeline page shows each activity stored during a gap of the stream
The timeline page SHALL load `/api/activities` again after each reconnection of the stream and
SHALL show each activity that was stored while the connection was down. It SHALL show that activity
exactly one time.

#### Scenario: A reconnection shows an activity stored during the gap
- **WHEN** the browser test ends the stream, gives the next answer of `/api/activities` one more
  activity, and lets the browser open the stream again
- **THEN** the page holds exactly one card with the id `card-<id>` of the activity of the gap
- **AND** that card is before the card of an older activity

### Requirement: The mark of the stream is live only while events arrive
While the connection is open, the timeline page SHALL show the mark `Live` only when a stream event
came within three ping intervals, and SHALL show `Not live` when no stream event came for three ping
intervals. A ping interval is 15 s, the keep-alive interval of `/api/stream/events`. A stream event
is the open of the stream, an SSE event named `ping`, and an event of an activity. The next stream
event SHALL set the mark to `Live` again. A lost connection SHALL set `Not live` at once.

#### Scenario: No event for three ping intervals expires the mark
- **WHEN** the browser test opens the page with a set clock, the stream opens and sends no event and
  no error, and the clock moves on by more than 45 s
- **THEN** the mark reads `Not live`

#### Scenario: A named ping keeps the mark live
- **WHEN** the browser test opens the page with a set clock, the stream opens and sends one SSE
  event named `ping` 40 s later, and the clock then moves on by 40 s
- **THEN** the mark reads `Live`
- **AND** when the clock moves on by 6 s more, the mark reads `Not live`

### Requirement: The timeline shows the state of its connection
The timeline page SHALL show one mark beside its heading, in a live region with `role="status"`: "Connecting" before the first answer of `/api/stream/events`, "Live" while the connection is open, and "Not live" when the connection is lost or the browser has no `EventSource`. The mark "Not live" SHALL give the time of the last answer of the service in UTC, if there was one.

#### Scenario: The connection opens, ends and opens again
- **WHEN** a browser in a time zone other than UTC loads the timeline, the stream opens at 22:40 UTC and its connection ends at 23:50 UTC
- **THEN** the mark is "Connecting", then "Live", then "Not live" with the time 22:40 UTC
- **AND** the mark is "Live" again when the stream opens again
- **AND** the time is that of the last event of the stream, when an event came after 22:40 UTC
- **AND** each mark has a contrast of 4.5:1 or more on its ground, in the light form and in the dark form

#### Scenario: The server refuses the stream
- **WHEN** `/api/stream/events` gives the status 503, so the browser closes the stream and does not connect again
- **THEN** the mark is "Not live", and the page asks for the stream again after 10 s

#### Scenario: A browser with no EventSource
- **WHEN** a browser with no `EventSource` loads the timeline
- **THEN** the mark is "Not live" with the time at which the list of activities came

### Requirement: The mark of the connection has a word and a shape
Each mark of the connection SHALL have a word and a shape of the design base, so color is not the only sign. The shape SHALL move only in the state "Live". It SHALL blink three times when the connection opens, and it SHALL NOT move with `prefers-reduced-motion`.

#### Scenario: The motion of the shape in a browser
- **WHEN** a browser opens the timeline and the connection opens, with no motion setting and then with `prefers-reduced-motion: reduce`
- **THEN** `document.getAnimations()` gives one animation of the mark "Live" with 3 iterations, and then no animation
- **AND** the proof is a check in a browser, with no test that reads a value of the style sheet

### Requirement: A failed first load of the timeline tells the fault
When the request of `/api/activities` gets no answer or an error status, the timeline page SHALL show one sentence that the timeline did not load and one sentence with the next step, and it SHALL show no loading text. An activity that the event stream gave before SHALL stay on the page.

#### Scenario: An error status or no answer
- **WHEN** the request of `/api/activities` gets the status 503 or no answer
- **THEN** the page has an element with `role="alert"` that tells the fault, and a sentence that tells the visitor to load the page again
- **AND** the text of the timeline does not hold "Loading"

#### Scenario: The stream gave an activity before the failure
- **WHEN** the event stream gives an activity, and the request of `/api/activities` then gets the status 503
- **THEN** the page shows the activity and the sentence about the fault

### Requirement: The event stream pages link a report of a mistake
The timeline page and the note page SHALL each have one link "Report a mistake" that opens a new issue of dan-petty/danielpetty.com with the name and the path of the page in its text. The link SHALL NOT hold the host, because the host is private and the issue is public.

#### Scenario: The text of the report link
- **WHEN** a browser opens the timeline page and the page of the note `note-1`
- **THEN** each page has one report link, and its text is `Page: timeline, /` and `Page: note, /notes/note-1`

### Requirement: The policy of the event stream names no outside origin
The Content-Security-Policy of each response of the app SHALL have `default-src 'self'` and SHALL name no outside origin.

#### Scenario: The policy names no outside origin
- **WHEN** a test reads the Content-Security-Policy of a response of the app
- **THEN** `default-src` is `'self'`
- **AND** each source of each directive is `'self'` or `'none'`

### Requirement: The event stream pages link the site icon
The timeline page and the note page SHALL link an SVG site icon from the event stream origin with a `link` element whose `rel` is `icon` and `type` is `image/svg+xml`. The icon SHALL be a copy of `site/favicon.svg`, and its `/static` address SHALL carry the `v` query of the static version.

#### Scenario: Each event stream page loads its icon without a fallback
- **WHEN** a browser opens `/` and `/notes/note-1` with no fixture answer for `/favicon.ico`
- **THEN** each page has one `link[rel="icon"]` whose address is on the event stream origin
- **AND** the icon request returns status 200
- **AND** the page records no console error and no unanswered-request fault

#### Scenario: The event stream icon copy is the front-page icon
- **WHEN** a test compares `services/event-stream/src/static/favicon.svg` with `site/favicon.svg`
- **THEN** the files are equal

### Requirement: The browser tests fail when a page links no valid icon
A browser test SHALL fail when the gallery page, the timeline page or the note page has no `link[rel="icon"]`, when the address of the link is not on the origin of the page, or when that address does not answer with status 200.

#### Scenario: A page has no icon link
- **WHEN** a browser test opens a page that has no `link[rel="icon"]`
- **THEN** the icon test fails at the count of the links

## ADDED Requirements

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

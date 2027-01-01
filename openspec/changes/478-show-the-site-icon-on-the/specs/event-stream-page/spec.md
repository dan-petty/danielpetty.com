## ADDED Requirements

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

### Requirement: The browser tests fail when a page has no icon
The browser tests SHALL answer no request for `/favicon.ico`. A page with no `link[rel="icon"]` SHALL record a page fault, so the browser test fails.

#### Scenario: A page with no icon and no fallback answer
- **WHEN** a browser test opens a page that links no icon and the fixture answers no `/favicon.ico`
- **THEN** the page records a console error or an unanswered-request fault
- **AND** the test fails

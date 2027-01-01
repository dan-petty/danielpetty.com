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

### Requirement: The browser tests fail when a page links no valid icon
A browser test SHALL fail when the gallery page, the timeline page or the note page has no `link[rel="icon"]`, when the address of the link is not on the origin of the page, or when that address does not answer with status 200.

#### Scenario: A page has no icon link
- **WHEN** a browser test opens a page that has no `link[rel="icon"]`
- **THEN** the icon test fails at the count of the links

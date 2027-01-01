## REMOVED Requirements

### Requirement: The policy of the event stream names only the two font origins
**Reason**: the pages load their fonts from the origin of the app.
**Migration**: none. The requirement "The policy of the event stream names no outside origin" replaces it.

## MODIFIED Requirements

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

## ADDED Requirements

### Requirement: The policy of the event stream names no outside origin
The Content-Security-Policy of each response of the app SHALL have `default-src 'self'` and SHALL name no outside origin.

#### Scenario: The policy names no outside origin
- **WHEN** a test reads the Content-Security-Policy of a response of the app
- **THEN** `default-src` is `'self'`
- **AND** each source of each directive is `'self'` or `'none'`

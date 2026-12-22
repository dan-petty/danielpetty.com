# Spec Delta

## ADDED Requirements

### Requirement: The handle badge is a keyboard button
The event stream timeline handle badge SHALL be a native `button` with `type="button"` that copies the ActivityPub handle on click, Enter and Space.

#### Scenario: Keyboard activation of the handle badge
- **WHEN** a test reads `services/event-stream/src/templates/index.html` and `services/event-stream/src/static/app.js`
- **THEN** the element with id `handleBadge` is a `button` with `type="button"` and `app.js` binds the copy action to its `click` event
- **AND** the browser activates that click event on Enter and Space because the element is a native button

# Spec Delta

## ADDED Requirements

### Requirement: The viewer keeps keyboard focus
The photo gallery viewer SHALL be a native modal `dialog` that keeps keyboard focus inside the viewer while it is open.

#### Scenario: Tab and Shift+Tab in the open viewer
- **WHEN** a test reads `k8s/pixelfed/gallery/site/index.html` and `k8s/pixelfed/gallery/site/gallery.js`
- **THEN** the element with id `viewer` is a `dialog`, and `gallery.js` opens it with `showModal()` and closes it with `close()`
- **AND** a modal dialog makes the page below inert, so Tab and Shift+Tab move only between the controls of the viewer

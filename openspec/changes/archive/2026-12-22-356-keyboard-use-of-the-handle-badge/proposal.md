# Proposal

## Why

The event stream timeline copies its ActivityPub handle from a `div` that a keyboard user cannot reach, and the photo gallery viewer is a `div` marked as a modal dialog that lets Tab move focus to the page below it. #356 asks for keyboard use of both controls; the review of pull request #353 (closed, merged) recorded both findings as outside the scope of the design-base change.

## What Changes

- Change the handle badge of `services/event-stream/src/templates/index.html` from a `div` to a native `<button type="button">`, keeping its classes, id, title and child content. The existing click handler in `services/event-stream/src/static/app.js` then copies the handle on click, Enter and Space. No `/static` file changes, so the `?v=2` query stays.
- Add an offline test to `services/event-stream/tests/test_design_base.py` that asserts the handle badge is a `button` with `type="button"` and that `app.js` binds the copy action to its `click` event.
- Change the gallery viewer of `k8s/pixelfed/gallery/site/index.html` from a `div` with `role="dialog"`, `aria-modal="true"` and `hidden` to a native `<dialog id="viewer" class="viewer" aria-label="Viewer">`.
- Change `k8s/pixelfed/gallery/site/gallery.js` to check `viewer.open`, open the viewer with `viewer.showModal()` and close it with `viewer.close()`. The native modal dialog makes the page below inert and keeps Tab and Shift+Tab inside the viewer. Keep the Escape behavior that leaves fullscreen first.
- Change `k8s/pixelfed/gallery/site/gallery.css` to hide a closed dialog with `.viewer:not([open])` and reset the user-agent dialog box so the viewer still covers the window.
- Add an offline test to `k8s/pixelfed/gallery/site/lib.test.js` that asserts the viewer is a `dialog` element and that `gallery.js` calls `showModal()` when it opens the viewer and `close()` when it closes it.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `event-stream-page`: add the requirement that the handle badge is a native keyboard button that copies the handle on click, Enter and Space.
- `gallery-page`: add the requirement that the viewer is a modal dialog that keeps keyboard focus inside it while open.

## Impact

- Code: `services/event-stream/src/templates/index.html`, `k8s/pixelfed/gallery/site/index.html`, `k8s/pixelfed/gallery/site/gallery.js`, `k8s/pixelfed/gallery/site/gallery.css`
- Tests: `services/event-stream/tests/test_design_base.py`, `k8s/pixelfed/gallery/site/lib.test.js`
- Dependencies: none
- Documents: none
- Deleted: the manual `hidden` attribute toggling of the gallery viewer and its `role="dialog"` and `aria-modal="true"` attributes; no files or functions are deleted

## Feasibility

**Premise verdict:** holds

- `services/event-stream/src/templates/index.html:48` is `<div class="phosphor-button phosphor-button--ghost phosphor-button--large handle-badge" id="handleBadge" title="Click to copy ActivityPub handle">`, with no `tabindex`, role or key handler. `services/event-stream/src/static/app.js:14` binds `handleBadge.addEventListener('click', ...)`, so a native `button` gives keyboard activation without new script code.
- `k8s/pixelfed/gallery/site/index.html:39` is `<div id="viewer" class="viewer" role="dialog" aria-modal="true" aria-label="Viewer" hidden>`. `k8s/pixelfed/gallery/site/gallery.js:254` and `:285` toggle `viewer.hidden`, and `gallery.js:356` checks `viewer.hidden`; no code keeps focus inside the viewer or makes the page below inert.
- `k8s/pixelfed/gallery/site/gallery.css:164` has `.viewer[hidden] { display: none; }` and `gallery.css:171` gives `.viewer` `display: flex`. A closed native dialog needs `.viewer:not([open])` because the page rule overrides the user-agent hidden state.
- `k8s/pixelfed/gallery/site/gallery.js:369` leaves fullscreen on Escape before the viewer closes. The native dialog fires `cancel` on Escape, so the plan handles that event to preserve the fullscreen step.
- #349 is closed and pull request #353 is closed and merged; the two findings are present in the merged tree. #356 is open.
- The repository has no browser test, so both new tests are offline source assertions; the browser supplies the native button activation and modal dialog focus containment. `make test` and `make test-gallery-page` run the two offline suites.

## Existing Tool Considered

No new library is needed: the HTML native `button` and `dialog` elements cover both needs. The issue's alternatives check names focus-trap (`https://deps.dev/npm/focus-trap`) as a maintained library that traps Tab in the viewer, but it does not make the handle badge a button, lacks inert handling of the page below and adds no tests. Using native `dialog` with `showModal()` avoids a new dependency and provides focus containment and inertness in the browser. The change builds no custom trap and deletes no internal code beyond the viewer's manual hidden toggling and ARIA attributes.

## Dependencies

None.

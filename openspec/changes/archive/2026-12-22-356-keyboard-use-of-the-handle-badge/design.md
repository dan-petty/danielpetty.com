# Design

## Context

See proposal.md - Why. The handle badge already has a click handler in `services/event-stream/src/static/app.js:14` and the design-base class `phosphor-button` in `services/event-stream/src/templates/index.html:48`. The gallery viewer is a `div` in `k8s/pixelfed/gallery/site/index.html:39` that `gallery.js` shows and hides through `viewer.hidden` at `gallery.js:254`, `:256`, `:285` and `:290`. Its style sheet hides the closed state with `.viewer[hidden]` at `gallery.css:164` and gives the open state `display: flex` at `gallery.css:171`.

## Goals / Non-Goals

**Goals:**

- Make the handle badge reachable and activatable from the keyboard with native button behavior and no new key handler.
- Open the gallery viewer as a modal dialog so the browser makes the page below inert and keeps Tab and Shift+Tab inside the viewer.
- Preserve the existing close button focus, opener focus restore, Escape handling and fullscreen step.
- Prove both changes with offline tests that the repository's existing test commands run.

**Non-Goals:**

- No new browser test in CI; the repository has no browser test and these are offline source tests.
- No focus-trap library or custom Tab handler.
- No change to the visual design, the gallery layout, the event stream `/static` files or the page cache headers.

## Decisions

- **Use a native `<button type="button">` for the handle badge.** The existing `app.js` click handler at `services/event-stream/src/static/app.js:14` already copies the handle. A native button is focusable by default and activates its click event on Enter and Space, so no keydown handler is added and no `/static` file changes. Rejected: a `div` with `tabindex="0"`, `role="button"` and a keydown handler, because it duplicates native button behavior and needs custom key code.
- **Use a native `<dialog>` with `showModal()` for the gallery viewer.** A modal dialog makes the page below inert and keeps Tab and Shift+Tab within the dialog without a library. Rejected: the `focus-trap` library named in the issue alternatives check, because it traps Tab but lacks inert handling of the page below and adds no tests; rejected also: a manual Tab handler, because it would duplicate the browser's modal dialog behavior.
- **Check `viewer.open` and call `showModal()` and `close()`.** `gallery.js` replaces `viewer.hidden` checks with `viewer.open`, opens with `viewer.showModal()` and closes with `viewer.close()`. The close button still receives focus on open and the opener receives focus on close. Rejected: keeping the `hidden` attribute on a `<dialog>`, because a closed dialog is already hidden by the browser and `hidden` does not make the dialog modal.
- **Handle the native `cancel` event.** Escape fires `cancel` on a modal dialog. The existing key handler at `gallery.js:369` leaves fullscreen first, so the `cancel` handler prevents the default close and closes only when the document is not in fullscreen; the existing key handler keeps its other keys. Rejected: letting the browser close the dialog on Escape, because that would close the viewer while it leaves fullscreen.
- **Reset the user-agent dialog box in `gallery.css`.** A closed `<dialog>` is hidden by the user agent, but the page rule `.viewer { display: flex; }` at `gallery.css:171` overrides that, so the style sheet uses `.viewer:not([open]) { display: none; }` instead of `.viewer[hidden]`. The modal dialog's default border, padding, margin and size limits are reset with zero, keywords and percentages that the design-base test accepts, so the viewer still covers the window. Rejected: keeping the old `[hidden]` rule, because the attribute is removed.
- **Test offline with the existing suites.** `test_design_base.py` parses `index.html` and reads `app.js` for the button element and click binding; `lib.test.js` reads `index.html` and `gallery.js` with `node:fs` for the `dialog` element, `showModal()` and `close()`. These run under `make test` and `make test-gallery-page` with no browser or network. Rejected: a browser test in this change, because the repository has no browser test runner.

## Risks / Trade-offs

- **The offline tests assert the dialog and its calls, not the browser's Tab loop.** Native modal dialog behavior is browser-owned and not reproducible offline without a browser; the test proves the page uses the modal dialog path, and the acceptance criterion is met by that standard behavior.
- **The dialog's user-agent box styles could change the full-window layout.** The plan resets border, padding, margin and max sizes and keeps `position: fixed; inset: 0`; `test_page_stylesheet_reads_only_base_variables` runs in `make test` to keep the style sheet within the design-base rules.
- **Escape in fullscreen could close the dialog too early.** The `cancel` handler checks fullscreen before closing, preserving the existing step that leaves fullscreen first.
- **A `<button>` inside the hero could inherit a different line box than the `div`.** The design-base class `phosphor-button` already styles the badge, and the page keeps its classes and content; the existing style-sheet test and the event stream tests run in `make test`.

## Open Questions

None.

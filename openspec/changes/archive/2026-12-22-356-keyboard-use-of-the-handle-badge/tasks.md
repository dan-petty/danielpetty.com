# Tasks

## 1. Make the handle badge a keyboard button

Kind: behavior. Reads: `services/event-stream/src/templates/index.html`, `services/event-stream/src/static/app.js`, `services/event-stream/tests/test_design_base.py`. Changes: `services/event-stream/src/templates/index.html`, `services/event-stream/tests/test_design_base.py`.

- [x] 1.1 In `services/event-stream/tests/test_design_base.py`, add a test that parses `services/event-stream/src/templates/index.html` and asserts the element with id `handleBadge` is a `button` with `type="button"`, and reads `services/event-stream/src/static/app.js` to assert the copy handler is bound to `handleBadge` on `click`.
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest tests/test_design_base.py` fails on the base because the handle badge is a `div`
- [x] 1.2 In `services/event-stream/src/templates/index.html`, change the handle badge from `<div ...>` to `<button type="button" ...>` and close it with `</button>`, keeping the `phosphor-button` classes, `handle-badge`, id `handleBadge`, title, span and svg. Leave `services/event-stream/src/static/app.js` and the `/static` `?v=2` query unchanged.
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest tests/test_design_base.py` passes

## 2. Open the gallery viewer as a modal dialog

Kind: behavior. Reads: `k8s/pixelfed/gallery/site/index.html`, `k8s/pixelfed/gallery/site/gallery.js`, `k8s/pixelfed/gallery/site/gallery.css`, `k8s/pixelfed/gallery/site/lib.test.js`. Changes: `k8s/pixelfed/gallery/site/index.html`, `k8s/pixelfed/gallery/site/gallery.js`, `k8s/pixelfed/gallery/site/gallery.css`, `k8s/pixelfed/gallery/site/lib.test.js`.

- [x] 2.1 In `k8s/pixelfed/gallery/site/lib.test.js`, add an offline test that reads `index.html` and `gallery.js` with `node:fs` and asserts the element with id `viewer` is a `dialog`, `gallery.js` calls `viewer.showModal()` when it opens the viewer and `viewer.close()` when it closes it, and no code toggles `viewer.hidden`.
  - Verification: `$ make test-gallery-page` fails on the base because the viewer is a `div` and `gallery.js` toggles `viewer.hidden`
- [x] 2.2 In `k8s/pixelfed/gallery/site/index.html`, change the viewer to `<dialog id="viewer" class="viewer" aria-label="Viewer">` and `</dialog>`, removing `role="dialog"`, `aria-modal="true"` and `hidden`. In `gallery.js`, check `viewer.open` instead of `viewer.hidden`, call `viewer.showModal()` when opening and `viewer.close()` when closing, keep the focus to `close` and the opener restore, and handle the dialog's `cancel` event so Escape leaves fullscreen first and otherwise closes the viewer. In `gallery.css`, replace `.viewer[hidden]` with `.viewer:not([open])` and reset the dialog's user-agent border, padding, margin, maximum width and height and width and height with values allowed by the design-base style-sheet test.
  - Verification: `$ make test-gallery-page && uv run --directory services/event-stream --locked --extra dev pytest tests/test_design_base.py` passes

## 3. Confirm both page changes with the repository checks

Kind: other. Reads: `Makefile`, `services/event-stream/tests/test_design_base.py`, `k8s/pixelfed/gallery/site/lib.test.js`. Changes: none.

- [x] 3.1 Run the event stream suite, the gallery page suite and the linter, and confirm both new tests pass and no existing check regressed.
  - Verification: `$ make test && make test-gallery-page && make lint` passes

## Workflow follow-up

- Pending a person: the merge of the pull request.
- Pending an agent: after the merge, on the merged default branch run `make test && make test-gallery-page` and post one comment with the result that both suites pass, including the new handle-badge button test and the gallery viewer dialog test.

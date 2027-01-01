# Proposal: #478

## Why

The timeline page, the note page and the gallery page link no icon (#478). The event-stream host answers `/favicon.ico` with 404, so the tab shows no icon and the console shows an error; the gallery tab gets the icon of Pixelfed. The browser tests hide this fault because `_fixture_answer` in `services/event-stream/tests/test_pages_browser.py` answers `/favicon.ico` with status 204.

## What Changes

- Copy `site/favicon.svg` to `services/event-stream/src/static/favicon.svg` and `k8s/pixelfed/gallery/site/favicon.svg`.
- Link the icon with `<link rel="icon" type="image/svg+xml">` in `services/event-stream/src/templates/index.html`, `services/event-stream/src/templates/note.html` and `k8s/pixelfed/gallery/site/index.html`. The two event-stream links use `/static/favicon.svg?v={{ static_version }}`; the gallery link is `favicon.svg`, relative to `/gallery/`.
- Add `site/favicon.svg` to the `pixelfed-gallery-site` ConfigMap generator in `k8s/pixelfed/gallery/kustomization.yaml`.
- Remove the `/favicon.ico` answer of `_fixture_answer`, extend the static link scan to icon links, and add tests that the three pages link a same-origin icon that returns status 200 with no page error and that each icon copy equals `site/favicon.svg`.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `event-stream-page`: the timeline and note pages link a same-origin site icon, and a browser test fails when a page links no valid icon.
- `gallery-page`: the gallery page links a same-origin site icon, and the `pixelfed-gallery-site` ConfigMap includes `favicon.svg`.

## Impact

- `services/event-stream/src/static/favicon.svg`, `services/event-stream/src/templates/index.html`, `services/event-stream/src/templates/note.html`.
- `k8s/pixelfed/gallery/site/favicon.svg`, `k8s/pixelfed/gallery/site/index.html`, `k8s/pixelfed/gallery/kustomization.yaml`.
- `services/event-stream/tests/test_pages_browser.py`, `services/event-stream/tests/test_static_assets.py`.
- The static version of the event stream changes because `static_version()` hashes every file under `src/static`, so each `/static` link of the two templates gets a new `v` query. No new dependency.

## Feasibility

- On commit `4545dc5`, `git grep -n 'rel="icon"' -- k8s services` prints no line. The front page does link `favicon.svg` (`site/index.html:29`), and `site/favicon.svg` exists; neither event-stream template nor the gallery `index.html` holds a `link` element for an icon.
- `services/event-stream/tests/test_pages_browser.py:245` answers every `/favicon.ico` with `{"status": 204}`, so the browser tests do not see the 404 of the event stream or the unanswered request of the gallery.
- The route handler `answer` in `test_pages_browser.py:301` serves `example.com` from the app, which answers `/favicon.ico` with 404 and a console error, and records an unhandled request of another host as a fault. The views `gallery`, `timeline` and `note` are in `VIEWS`, so removing the fixture answer makes a page with no icon fail `test_page_is_readable`.
- `kustomize build k8s/pixelfed` renders the gallery manifests today. `test_gallery_configmaps_hold_each_file_of_the_page` in `test_design_base.py:330` requires the `pixelfed-gallery-site` list to hold every file of `k8s/pixelfed/gallery/site/`, so the new `favicon.svg` file and the Kustomization entry must arrive together.
- `services/event-stream/src/static_assets.py` computes `static_version()` from every file under `src/static`, and `/static` responses have `Cache-Control: public, max-age=31536000, immutable`. The event-stream icon link therefore carries `?v={{ static_version }}` as the existing template version test requires; the gallery route `/gallery` sends `Cache-Control: private, no-cache`, so its relative icon needs no version.
- Not shown: the browser suite was not run on the planning host because Chromium is not installed. The code paths above confirm the fault and its coverage.

**Premise verdict:** holds

## Existing Tool Considered

The HTML Living Standard `link` element with `rel="icon"` (MDN, "The External Resource Link element" and the `rel` attribute) covers the need. The icon file exists in `site/favicon.svg`, and no library is needed. The change builds no tool. It deletes the `case _, "/favicon.ico"` arm of `_fixture_answer` in `services/event-stream/tests/test_pages_browser.py` and adds no internal code beyond the copies and the links.

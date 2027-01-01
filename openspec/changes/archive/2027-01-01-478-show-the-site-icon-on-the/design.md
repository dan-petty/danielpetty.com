# Design: show the site icon on the server pages

## Context

The front page links `site/favicon.svg` with `<link rel="icon" href="favicon.svg" type="image/svg+xml">`. The event stream serves its static files from `/static` with an immutable cache policy and a content version, and the gallery serves its files from the ConfigMap `pixelfed-gallery-site` through the route `/gallery` with `Cache-Control: private, no-cache`. See `proposal.md` for the fault.

## Goals / Non-Goals

**Goals:**

- The timeline, note and gallery pages show the same icon as the front page from their own origin, with no console error and no request for `/favicon.ico`.
- A browser test fails when a page links no valid icon.

**Non-Goals:**

- A new icon design, a different icon format such as `favicon.ico`, or a manifest of icons.
- A change of the cache policy of `/static` or `/gallery`.

## Decisions

### Decision: serve a copy from each origin

Copy `site/favicon.svg` to `services/event-stream/src/static/favicon.svg` and `k8s/pixelfed/gallery/site/favicon.svg`, and link the local file from each page.

Rejected:

- An absolute URL to the front-page `favicon.svg`: it leaves the page origin, which the issue rejects, and the event-stream policy has `default-src 'self'` and names no outside origin.
- A `data:` URI in each template: `default-src 'self'` refuses `data:`, and the same SVG would be copied into every rendered page.

### Decision: version the event-stream icon address

The timeline and note templates link `/static/favicon.svg?v={{ static_version }}`. The `/static` middleware sends an immutable cache header for a year, and the existing requirement gives every `/static` address the computed version. `static_version()` hashes every file under `src/static`, so a changed icon changes the version and its address with no hand-set number.

Rejected:

- An unversioned `/static/favicon.svg`: a browser would keep an old icon for a year, and the template version check requires the query.
- A route for `/favicon.ico` that returns the SVG: it mislabels the content type and leaves the page with no `link[rel="icon"]`.

### Decision: link the gallery icon with a relative address

The gallery page links `favicon.svg`, which resolves to `/gallery/favicon.svg`. Apache serves the file from the existing ConfigMap mount at `/var/www/public/gallery`, and `/gallery` sends `Cache-Control: private, no-cache`, so the icon needs no version. Add `site/favicon.svg` to the `files` list of `pixelfed-gallery-site`.

Rejected:

- Another ConfigMap and mount: the icon is one file with no folder, and the existing gallery ConfigMap already holds the page's files.

### Decision: remove the `/favicon.ico` fixture answer and test the icon in the browser

Delete `case _, "/favicon.ico"` from `_fixture_answer` in `test_pages_browser.py`. Playwright answers each request for `/favicon.ico` itself in its driver (`_isFavicon`), so the route handler and the page events never see such a request. Only the new test can find a page with no icon. Add a browser test over the `gallery`, `timeline` and `note` views that asserts the count of `link[rel="icon"]` is one, checks that the address of the link has the page origin, fetches it and asserts status 200, and asserts no faults. Extend `_StaticLinks` in `test_static_assets.py` to collect `link[rel="icon"]`, and add a test that each icon copy equals `site/favicon.svg`.

Rejected:

- Keeping the fixture answer and only adding a structural link test: the fixture is code that no request reaches, and the new test covers the link and the icon file.

## Risks / Trade-offs

- The copies of `site/favicon.svg` can drift from the front-page icon -> `test_static_assets.py` compares both copies with `site/favicon.svg`, the same pattern as the design-base copy check.
- Playwright hides `/favicon.ico` requests -> the icon test asserts the count of `link[rel="icon"]`, the page origin and the status 200 as its guard.

## Open Questions

None.

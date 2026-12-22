# Proposal

## Why

The event stream service sends each file under `/static` with no `Cache-Control` header, so a browser can keep `style.css` and `app.js` after a deploy and pair a new page with an old stylesheet or script (#354). Pull request #353 (closed and merged) added a hand-set `?v=2` query to the template links, which fixes one deploy only: a later change of a static file needs a person to raise the number.

## What Changes

- Add an ASGI middleware that sets `Cache-Control: public, max-age=31536000, immutable` on each successful or not-modified HTTP response (status `200`, `206`, or `304`) whose path starts with `/static/`, and register it on the FastAPI app beside the Content-Security-Policy middleware. Error responses (`4xx`/`5xx`) under `/static/` receive no immutable cache header.
- Add a helper that computes a short SHA-256 version from the relative path and content of every file under `services/event-stream/src/static`, and expose it to the Jinja2 templates as `static_version`. The timeline page and the note page use `?v={{ static_version }}` in place of the hand-set `?v=2` in each `/static` link, so a deploy that changes a static file changes the link address with no person step.
- Replace `test_event_stream_static_links_have_one_version` with tests in `services/event-stream/tests/test_static_assets.py`: a GET for `/static/style.css` and `/static/app.js` carries the cache header; the computed version changes when a file in a temporary copy of the static directory changes; each `/static` link of the rendered timeline page and note page has `v` equal to the computed version; an unversioned static link fails a template link test that names the template and the link; and `README.md` and `services/event-stream/README.md` state the cache policy and no longer say that `/static` sets no `Cache-Control`.
- Update the "Design Base of the Pages" section of `README.md` and add a static files section to `services/event-stream/README.md` with the cache policy and the computed version query.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `event-stream-page`: the static address version changes from a hand-set number to a value computed from the static content, and new requirements cover the `/static` cache header, the documentation of the cache policy, and the unversioned static link test.

## Impact

- Code: `services/event-stream/src/static_assets.py` (new), `services/event-stream/src/main.py`, `services/event-stream/src/templates/index.html`, `services/event-stream/src/templates/note.html`
- Tests: `services/event-stream/tests/test_static_assets.py`, `services/event-stream/tests/test_design_base.py`
- Documents: `README.md`, `services/event-stream/README.md`
- Dependencies: none
- Deleted: the hand-set `?v=2` query values and the raise-the-number comments in the two templates, and the test `test_event_stream_static_links_have_one_version` that requires a numeric hand-set query

## Feasibility

**Premise verdict:** holds

- The base tree passes `uv run --directory services/event-stream --extra dev pytest` with 116 tests (FastAPI 0.168.4, Starlette 1.10.0, Jinja2 3.1.6, httpx 0.29.0).
- A GET through `httpx.ASGITransport(app=src.main.app)` for `/static/style.css` returns 200 with `etag` and `last-modified` and no `cache-control`; `/static/app.js` gives the same. `services/event-stream/src/main.py:113` registers only `ContentSecurityPolicyMiddleware`, and `services/event-stream/src/security.py` sets only `Content-Security-Policy`.
- `services/event-stream/src/main.py:115-117` mounts `StaticFiles` at `/static`, and `services/event-stream/Dockerfile` copies `src/` into the image, so the static files and the templates are in the same image as the app.
- Each `/static` link in `services/event-stream/src/templates/index.html` and `services/event-stream/src/templates/note.html` carries the hand-set query `?v=2`, and `services/event-stream/tests/test_design_base.py:326` requires `v` to be a number and the same for all links.
- `README.md:504-507` states that the app sets no `Cache-Control` for `/static` and tells a person to raise the number; `services/event-stream/README.md` has no `/static` cache policy statement. Both documents need the new policy.
- The issue premise therefore holds: `/static` has no cache policy, and the deploy version of the static links is hand-set.

## Existing Tool Considered

WhiteNoise (https://deps.dev/pypi/whitenoise), MIT and maintained (last activity 2026-02-27), serves static files of a WSGI app and sets a `Cache-Control` max-age. It covers only the cache header: the service is the ASGI app at `services/event-stream/src/main.py:107`, while WhiteNoise targets WSGI, and WhiteNoise does not add a deploy version to template links. The change builds a small pure ASGI middleware and a content-hash helper in `services/event-stream/src/static_assets.py`: about 600 tokens to build, keep and fix, and about 1 hour elapsed. It deletes the hand-set `?v=2` values and the raise-the-number comments in the two templates, and the obsolete test `test_event_stream_static_links_have_one_version`.

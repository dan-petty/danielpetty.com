# Tasks

## 1. Give `/static` a documented cache policy

Kind: behavior. Reads: `services/event-stream/src/main.py`, `services/event-stream/src/security.py`, `services/event-stream/tests/test_static_assets.py`, `README.md`, `services/event-stream/README.md`. Changes: `services/event-stream/src/static_assets.py` (new), `services/event-stream/src/main.py`, `services/event-stream/tests/test_static_assets.py`, `README.md`, `services/event-stream/README.md`.

- [x] 1.1 Write the failing tests in `services/event-stream/tests/test_static_assets.py`: a GET for `/static/style.css` and `/static/app.js` through the ASGI app returns status 200 and `Cache-Control: public, max-age=31536000, immutable`; GET requests for `/static/missing.css` (404), `/`, and `/staticfoo` do not receive that header; and a test reads `README.md` and `services/event-stream/README.md` and requires that both state `Cache-Control: public, max-age=31536000, immutable` for `/static` and neither says that `/static` sets no `Cache-Control`.
  - Verification: `$ make test` fails on the base

- [x] 1.2 Add `StaticCacheControlMiddleware` to `services/event-stream/src/static_assets.py` as a pure ASGI middleware that sets `Cache-Control: public, max-age=31536000, immutable` on `http.response.start` only when the HTTP path starts with `/static/` and the response status is `200`, `206`, or `304`, and forwards all other responses and scopes unchanged, and register it on the FastAPI app in `services/event-stream/src/main.py` beside `ContentSecurityPolicyMiddleware`. Update `README.md` ("Design Base of the Pages") and `services/event-stream/README.md` (a "Static files" section) to state the `/static` cache policy and remove the statement that the app sets no `Cache-Control`.
  - Verification: `$ make test` passes

## 2. Version each `/static` template link from the static content

Kind: behavior. Reads: `services/event-stream/src/main.py`, `services/event-stream/src/templates/index.html`, `services/event-stream/src/templates/note.html`, `services/event-stream/tests/test_static_assets.py`, `services/event-stream/tests/test_design_base.py`, `services/event-stream/tests/test_object_routes.py`, `README.md`, `services/event-stream/README.md`. Changes: `services/event-stream/src/static_assets.py`, `services/event-stream/src/main.py`, `services/event-stream/src/templates/index.html`, `services/event-stream/src/templates/note.html`, `services/event-stream/tests/test_static_assets.py`, `services/event-stream/tests/test_design_base.py`, `README.md`, `services/event-stream/README.md`.

- [x] 2.1 Write the failing tests in `services/event-stream/tests/test_static_assets.py`: the computed version of `services/event-stream/src/static` equals the version of a temporary copy and changes after one file of the copy changes; each `/static` link of the rendered timeline page and note page has `v` equal to the computed version; and a template link check reports an unversioned `/static/style.css` link with the template name and the link. Delete the obsolete `test_event_stream_static_links_have_one_version` test from `services/event-stream/tests/test_design_base.py`.
  - Verification: `$ make test` fails on the base

- [x] 2.2 Add `STATIC_DIR`, `static_version(static_dir: Path = STATIC_DIR) -> str` and the content hash to `services/event-stream/src/static_assets.py`. The hash walks every file under the directory in sorted relative-path order, hashes each relative POSIX path and file bytes into SHA-256 with separators, and returns the first 12 hexadecimal characters. In `services/event-stream/src/main.py`, use the same `STATIC_DIR`, compute the version once, and register it as the Jinja2 global `static_version`. Replace each hand-set `?v=2` in `services/event-stream/src/templates/index.html` and `services/event-stream/src/templates/note.html` with `?v={{ static_version }}` and remove the comments that tell a person to raise the number.
  - Verification: `$ make test` passes

- [x] 2.3 Update the "Design Base of the Pages" section of `README.md` and the "Static files" section of `services/event-stream/README.md` to state that the service computes the version from the content of `services/event-stream/src/static` and that a static file change changes the link address with no hand-set number, removing the instruction to raise the number.
  - Verification: `$ make test && ! grep -q "raise the number" README.md` passes

## 3. Run the repository checks

Kind: other. Reads: the changed files. Changes: none.

- [x] 3.1 Run the test suite and the linter of the repository on the completed change.
  - Verification: `$ make test && make lint` passes

## Workflow follow-up

- Pending an agent: after the merge and the deploy, run `curl -sI https://<host>/static/style.css` and confirm the response carries `cache-control: public, max-age=31536000, immutable`, and run `curl -s https://<host>/` and confirm each `/static` link carries the same `v` query computed from the static content; the review agent posts both results in one comment.
- Pending a person: the merge of the pull request.

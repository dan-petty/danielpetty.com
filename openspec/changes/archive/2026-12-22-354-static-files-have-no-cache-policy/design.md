# Design

## Context

See `proposal.md` for the motivation and `specs/event-stream-page/spec.md` for the required behavior. The service is the FastAPI/Starlette ASGI app in `services/event-stream/src/main.py`. It mounts `StaticFiles` at `/static` and renders the timeline page and the note page from `src/templates` with Jinja2. `src/security.py` already uses the pure ASGI middleware form to add the Content-Security-Policy header without wrapping streamed response bodies.

## Goals / Non-Goals

**Goals:**
- Give every response for a file under `/static/` the documented long-lived cache policy.
- Derive the template version query from the static file content, so a deploy that changes a static file changes the link addresses with no person step.
- Make a template link without that version fail the test suite with a message that names the template and the link.
- Keep the documentation and the tests in the same pull request.

**Non-Goals:**
- Change the cache policy of the gallery route or the Pixelfed manifests.
- Add a build step, a static asset pipeline, or a new runtime dependency.
- Read a deploy tag or commit from the environment or the Kubernetes API.

## Decisions

- **Pure ASGI middleware for the cache header.** Add `StaticCacheControlMiddleware` in a new `services/event-stream/src/static_assets.py`, modeled on `ContentSecurityPolicyMiddleware`. On HTTP scopes whose path starts with `/static/`, set `Cache-Control: public, max-age=31536000, immutable` on `http.response.start` only when the response status is `200`, `206`, or `304`, and forward all other responses and scopes unchanged. Register it on the app beside the CSP middleware. Guarding by status prevents caching 404 or transient 5xx responses as immutable for a year while matching the existing header middleware pattern.
  - Rejected: WhiteNoise. It targets WSGI, while this app is ASGI, and it does not version template links.
  - Rejected: a Traefik or ingress cache header. The acceptance criterion is a response of the service, and the policy must hold on local development and behind any proxy.
- **Content hash, not a deploy setting.** Add `static_version(static_dir: Path = STATIC_DIR) -> str` to `src/static_assets.py`. It walks the files under the directory in sorted relative-path order, feeds each relative POSIX path and each file's bytes into SHA-256 with separators, and returns the first 12 hexadecimal characters. This changes when a file's name or content changes, ignores file timestamps and deploy environment, and needs no setting. Compute it once when the module starts and expose it to Jinja2 as the global `static_version`; both templates render `?v={{ static_version }}`. The image copies `src/` together with the templates, so the hash describes the files in that image.
  - Rejected: the commit SHA or image tag from an environment variable. The deployment uses the fixed tag `main`, and the Image Updater writes a digest into Application state, not a pod environment variable. No such setting exists.
  - Rejected: a hand-set query number. The issue evidence and the current templates show that a person must raise it after a static file changes.
- **Cache policy matches the versioned address.** Use `public, max-age=31536000, immutable`, so a browser can keep a versioned file for a year without revalidation. A changed static file changes the hash, so the page points at a new address. This follows the project's existing immutable policy for media in `k8s/pixelfed/ingress.yaml` and the MDN Cache-Control guidance.
  - Rejected: `private, no-cache`. It forces revalidation on each request and does not use the versioned address; it fits the gallery's fixed names, not these links.
- **Tests in `services/event-stream/tests/test_static_assets.py`.** Replace the numeric-version test in `test_design_base.py` with:
  - an ASGI GET of `/static/style.css` and `/static/app.js` that asserts status 200 and the exact cache header, plus negative checks asserting that a 404 under `/static/` (e.g., `/static/missing.css`) and non-`/static/` paths (`/`, `/notes/<id>`, `/staticfoo`) do not receive `Cache-Control: public, max-age=31536000, immutable`;
  - a version test that copies the static directory to `tmp_path`, asserts the copy's version equals the source version, changes one file in the copy, and asserts the versions differ;
  - a rendered-page test that gets `/` and a note page through the ASGI app, parses every stylesheet and script link whose path starts with `/static/`, and asserts its `v` query equals the computed version;
  - a template-link check that scans both templates and reports each `/static` link with no matching `v` query as `<template>: <link>`, with a synthetic unversioned link proving the failure names both;
  - a documentation test that reads `README.md` and `services/event-stream/README.md`, requires the exact cache policy string for `/static`, and refuses the statement that `/static` sets no `Cache-Control`.
- **Documentation.** In `README.md`, replace the hand-set-number paragraph in "Design Base of the Pages" with the computed version and cache policy. In `services/event-stream/README.md`, add a short "Static files" section with the same policy and version rule.

## Risks / Trade-offs

- **Immutable cache and an unchanged hash** → The hash covers relative paths and bytes of every file under `src/static`, including nested `design/` files, so any static edit changes the query and no stale immutable entry is reused. Template-only changes do not need a new static address.
- **Hash computed at import time** → A deploy creates a new image and process, so the value matches the files of that image. Local development with `--reload` restarts on source changes. The test of the helper proves a changed directory changes the version.
- **Middleware path matching** → The middleware applies to paths starting with `/static/` only, so the gallery and API responses keep their existing cache headers. The CSP middleware continues to apply to every HTTP response, including `/static` files.
- **A future template bypasses the checker** → The test scans every stylesheet and script link in both event stream templates and fails with the template and link, so adding an unversioned `/static` link fails CI.

## Open Questions

None.

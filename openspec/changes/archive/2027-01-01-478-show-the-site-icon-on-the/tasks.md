# Tasks

## 1. The pages serve and link the site icon

Kind: behavior. Changes: `services/event-stream/tests/test_pages_browser.py`, `services/event-stream/tests/test_static_assets.py`, `services/event-stream/src/static/favicon.svg`, `services/event-stream/src/templates/index.html`, `services/event-stream/src/templates/note.html`, `k8s/pixelfed/gallery/site/favicon.svg`, `k8s/pixelfed/gallery/site/index.html`, `k8s/pixelfed/gallery/kustomization.yaml`.

- [x] 1.1 Change the tests first. In `services/event-stream/tests/test_pages_browser.py`, delete the `case _, "/favicon.ico": return {"status": 204}` arm of `_fixture_answer` and add a test over the `gallery`, `timeline` and `note` views. The test asserts the count of `link[rel="icon"]` is one, before the check of the address, checks that its address has the page origin, requests it through the route handler and asserts status 200, and asserts `view.faults == []`. In `services/event-stream/tests/test_static_assets.py`, make `_StaticLinks` collect `link[rel="icon"]` addresses as well as style sheets and scripts, and add a test that `services/event-stream/src/static/favicon.svg` and `k8s/pixelfed/gallery/site/favicon.svg` each equal `site/favicon.svg`. The icon test and the icon copy test fail while the icons are absent.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_pages_browser.py tests/test_static_assets.py`
- [x] 1.2 Copy `site/favicon.svg` to `services/event-stream/src/static/favicon.svg`, and add `<link rel="icon" type="image/svg+xml" href="/static/favicon.svg?v={{ static_version }}">` to the `<head>` of `services/event-stream/src/templates/index.html` and `services/event-stream/src/templates/note.html` before the design-base comment.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_pages_browser.py tests/test_static_assets.py tests/test_design_base.py`
- [x] 1.3 Copy `site/favicon.svg` to `k8s/pixelfed/gallery/site/favicon.svg`, add `<link rel="icon" type="image/svg+xml" href="favicon.svg">` to the `<head>` of `k8s/pixelfed/gallery/site/index.html` before the design-base comment, and add `site/favicon.svg` to the `files` list of the `pixelfed-gallery-site` entry of `configMapGenerator` in `k8s/pixelfed/gallery/kustomization.yaml`.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_pages_browser.py tests/test_static_assets.py tests/test_design_base.py`
  - Verification: `$ make k8s-policy`
  - Verification: `$ kustomize build k8s/pixelfed | grep -q 'favicon.svg'`

## 2. Checks and archive

Kind: verification. Changes: none.

- [x] 2.1 Run the repository checks and confirm the ConfigMap key and both lint suites.
  - Verification: `$ make test && make test-gallery-page && make k8s-policy && make lint`
- [x] 2.2 Archive the change in the last commit of the pull request.
  - Verification: `$ ls openspec/changes/archive | grep -- -478-show-the-site-icon-on-the`

## Workflow follow-up

- Pending an agent: after the merge, run `make test && make test-gallery-page && make k8s-policy` on the merged default branch and post one comment that holds the line `<!-- devops-roadmap-agent-result -->` with the result that each command passes, including the browser tests for the gallery, the timeline and a note with no `/favicon.ico` fixture answer and the ConfigMap check for `favicon.svg`.
- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.

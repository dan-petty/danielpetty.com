# Tasks

## 1. The browser test

Kind: test-only edits. Changes: `services/event-stream/tests/test_pages_browser.py`, `services/event-stream/tests/conftest.py`, `services/event-stream/pyproject.toml`, `services/event-stream/uv.lock`.

- [x] 1.1 Add `pytest-playwright` to the extra `dev` and to the lock file.
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest --help | grep -c -e '--browser='` prints `1`
- [x] 1.2 Add the test of each page and the test of each check.
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest tests/test_pages_browser.py` shows 34 passed tests on a host with Chromium
- [x] 1.3 Confirm that the test finds a page that is broken. Set `min-width: 90rem` on `.activity-content` in `src/static/style.css`, then `--color-fg-muted: #72726c` in `src/static/design/tokens-light.css`, then `outline: none` for `:focus-visible` in the style sheets of the gallery. Run the test after each edit and undo the edit.
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest tests/test_pages_browser.py -k test_page_is_readable` fails after each edit, and names the page, the width, the theme and the element
- [x] 1.4 Run the browser tests after the tests of the service.
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest` passes with no error of an event loop

## 2. The CI job

Kind: workflow. Changes: `.github/workflows/ci.yml`.

- [x] 2.1 Give pytest the browser channel of the runner image.
  - Verification: `$ yq '.jobs["test-event-stream"].steps[-1].run' .github/workflows/ci.yml | grep -c -e '--browser-channel chrome'` prints `1`
- [x] 2.2 Confirm that the workflow passes its linters.
  - Verification: `$ actionlint .github/workflows/ci.yml && zizmor --offline .github/workflows/ci.yml` exits 0 with no finding

## 3. Documents

Kind: documents. Changes: `README.md`, `services/event-stream/README.md`.

- [x] 3.1 Describe the test and the install of Chromium for a local run.
  - Verification: `$ grep -c -F 'playwright install chromium' README.md services/event-stream/README.md` prints `1` for each file

## Workflow follow-up

- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.
- Pending an agent: read the job `Test & Lint Event Stream Service` in the CI run of the pull request. The log must show the browser tests as passed and none as skipped, and the step `Run Pytest Test Suite` must need less than 5 minutes.

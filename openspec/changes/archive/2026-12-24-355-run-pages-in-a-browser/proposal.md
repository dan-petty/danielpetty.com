# Proposal: #355

## Why

No committed test opened a page of this repository in a browser (#355). The specs `gallery-page` and `event-stream-page` ask for text contrast of 4.5:1 and for no sideways scroll, and each names a check in a browser as its proof. Renders by hand gave that proof one time, so a later change of a page could break these requirements with no failed check.

## What Changes

- `services/event-stream/tests/test_pages_browser.py`: a new test opens the gallery, the viewer of the gallery, the timeline and a note in Chromium. It uses 400 px and 1280 px in the light and the dark theme, with fixture data. It also opens the gallery and the timeline with no data, because they then show a screen panel. A test fails on a sideways scroll, on a text pair below 4.5:1, on a control with no focus indicator, on an error of the page and on a request that no fixture answers. Each check has its own test with a page that is broken on purpose.
- `services/event-stream/tests/conftest.py`: the browser tests run last.
- `services/event-stream/pyproject.toml` and `uv.lock`: the extra `dev` holds `pytest-playwright`.
- `.github/workflows/ci.yml`: the job `Test & Lint Event Stream Service` gives pytest the option `--browser-channel chrome`.
- `README.md` and `services/event-stream/README.md` describe the test and the install of Chromium for a local run.
- The change alters no behavior that a visitor of the site observes: it adds a test, a dev dependency and a CI option. It sets `skip_specs: true`.
- The change fits one pull request.

## Capabilities

None. The change has no spec delta.

## Impact

- The test needs 35 to 45 seconds on a development host for 34 cases. The job has a limit of 10 minutes.
- The image does not change: its build installs no extra.
- The path filter of the publish job names `services/event-stream/` and the workflow file, so the merge of this change publishes one new build of the event stream image.

## Feasibility

- The list of software of the runner image `ubuntu-26.04` (actions/runner-images, `images/ubuntu/Ubuntu2604-Readme.md`, version 20261214.36.1) names Google Chrome 159.0.8154.58. The CI of dan-petty/devops-cli starts the same browser with the Playwright channel `chrome`.
- `uv sync --locked --extra dev` installs `pytest-playwright` 0.10.0 and `playwright` 1.66.1 on Python 3.15.3, and `pytest --help` then lists `--browser` and `--browser-channel`.
- The 34 cases pass in a network namespace with no connection (`unshare -rn`), so the test needs no network.
- Without the order of `conftest.py`, 78 tests of the service fail or stop with an error after the browser tests. Playwright keeps its event loop open in the thread of pytest until the session ends, and `pytest-asyncio` cannot start another loop there.

## Existing Tool Considered

[Playwright](https://playwright.dev/python/) with `pytest-playwright` (Apache-2.0, maintained by Microsoft) starts the browser, sets the window and the color setting, answers the requests and gives the options of pytest. The change uses it for each of these parts. Playwright has no check of a contrast ratio, so the test computes the ratio with the formula of WCAG 2.2 in about 75 lines. `axe-playwright-python` has such a check, but it gives no result for the text of a screen panel (`design.md`). The change deletes no internal code.

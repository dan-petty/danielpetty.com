# Proposal

## Why

Issue #122 reports that `pre-commit run --all-files` fails on main at 9c258b3, because line 27 of the event-stream stylesheet ends with a space and the `trailing-whitespace` hook rewrites that line. No workflow runs the hooks, so CI hides the failure, and a commit that touches the file fails its hook.

## What Changes

- Remove the one space after `background-image:` on line 27 of `services/event-stream/src/static/style.css`, so the `trailing-whitespace` hook of `.pre-commit-config.yaml` changes no file.
- Add `services/event-stream/tests/test_static_assets.py`, which reads the stylesheet and fails when a line ends with a space or a tab, so the existing event-stream test job fails when the problem returns.
- The change has no spec delta: it alters no behavior that a consumer observes, because one space in a CSS declaration is insignificant and the new test only guards the file.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Code: `services/event-stream/src/static/style.css`, `services/event-stream/tests/test_static_assets.py`

## Feasibility

- The probe line reads word for word: The path `services/event-stream/src/static/style.css` is a file of the staging commit.
- The probe line reads word for word: The path `.pre-commit-config.yaml` is a file of the staging commit.
- `read_file services/event-stream/src/static/style.css` lines 24 to 32 shows the declaration with one space before the line break: `services/event-stream/src/static/style.css:27:background-image:`.
- The value of that declaration continues on the next two lines: `services/event-stream/src/static/style.css:28:radial-gradient(at 0% 0%` and `services/event-stream/src/static/style.css:29:radial-gradient(at 100% 100%`, so the fix removes the space only.
- `.pre-commit-config.yaml:20:- id: trailing-whitespace` is the hook that rewrites a trailing space, and `.pre-commit-config.yaml:8:rev: v6.0.0` pins the hook repository.
- The second premise holds: the workflow holds no hook step, as `.github/workflows/ci.yml:14:name: Validate K8s`, `.github/workflows/ci.yml:27:name: Test & Lint Event Stream Service`, `.github/workflows/ci.yml:48:name: Validate Docker Compose Config`, `.github/workflows/ci.yml:73:name: Test Gallery Page Logic` and `.github/workflows/ci.yml:83:name: Build & Publish Event Stream Image` show.
- The hook run itself is not checked: this run holds read-only tools and runs no command, so `pre-commit run --all-files` at 9c258b3 is not checked.
- The claim that line 27 is the only offending file is not checked: no tool of this run runs the hooks over all files.
- The first checks that the implementation runs against the real system: `pre-commit run --all-files` on a workstation with pre-commit 4.7.0, and `uv run devops ci test services/event-stream/tests/test_static_assets.py` in the checkout.
- `uv run devops ci test services/event-stream/tests/test_static_assets.py` needs a checkout of the repository and the `devops` client of the image as preconditions; it reaches no network, no cluster and no real scanner.
- The plan introduces no program outside the image: `uv`, `devops`, `pytest`, `pre-commit` and `git` are tools of the image, so no runner capability is added and no pod setting changes; the pod keeps its read-only root and the new test writes no file.
- A failure of the new test is the failure class `test`, with action `repair`.
- `references style.css` lists 3 files: `services/event-stream/tests/test_security_headers.py` line 64, `services/event-stream/src/templates/index.html` line 13 and `services/event-stream/src/templates/note.html` line 8; a design decision names each and says why it stays unchanged.

## Existing Tool Considered

The open tool `pre-commit` with the `trailing-whitespace` hook of `pre-commit-hooks`, pinned at rev v6.0.0 in `.pre-commit-config.yaml`, covers the check. The change adopts that tool, builds no tool of its own and deletes no internal code; it removes one space and adds a pytest guard that the event-stream dev extra already supports.

## Dependencies

None.

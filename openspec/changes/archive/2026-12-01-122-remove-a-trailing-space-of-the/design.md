# Design

## Decisions

- **Keep the fix to the stylesheet and prove it with the existing `trailing-whitespace` hook, and add no workflow that runs the hooks.**: The issue asks for one line and names `pre-commit run --all-files` as the done-when, and the hook at `.pre-commit-config.yaml:20:- id: trailing-whitespace` fails when a trailing space returns.
- **Add a pytest guard, `services/event-stream/tests/test_static_assets.py`, that fails when a line of the stylesheet ends with a space or a tab.**: AGENTS.md rule 10 asks for a check that fails when the problem returns, and no job of the CI workflow runs the hooks; the guard runs in the existing event-stream test job, so no workflow file changes.
- **Leave `services/event-stream/src/templates/index.html`, `services/event-stream/src/templates/note.html` and `services/event-stream/tests/test_security_headers.py` unchanged.**: The `references style.css` answer lists those 3 files; each names the stylesheet by its URL or serves it, and the removal of one space changes no URL and no header.
- **Give the group the verify `uv run devops ci test services/event-stream/tests/test_static_assets.py`.**: It is one command that fails on the base commit and passes after the fix, and it gives the same answer on each run.

## Rejected alternatives

- **Add a workflow that runs `pre-commit run --all-files` on each push and pull request.**: The issue asks for one line and the refine block rejects the workflow. The CI workflow holds 5 jobs and no hook step, as `.github/workflows/ci.yml:14:name: Validate K8s` and `.github/workflows/ci.yml:27:name: Test & Lint Event Stream Service` show, and the guard test covers recurrence inside the existing test job.
- **Reflow the `background-image` declaration so that the whole value sits on one line.**: The issue asks to remove the space only. The value continues on lines 28 and 29, as `services/event-stream/src/static/style.css:28:radial-gradient(at 0% 0%` shows, so a reflow changes 3 lines for no gain.
- **Use `! git grep` with the literal `background-image: ` as the verify of the group.**: The literal ends with a space, so a reader that splits the literal from the paths on whitespace takes `background-image:`, which still matches `services/event-stream/src/static/style.css:27:background-image:` after the fix, and the negative search would fail.

## Unchanged references

- `services/event-stream/src/templates/index.html` (URL reference): It links `/static/style.css`; the removal of one space changes no URL.
- `services/event-stream/src/templates/note.html` (URL reference): It links `/static/style.css`; the removal of one space changes no URL.
- `services/event-stream/tests/test_security_headers.py` (URL reference): It serves `/static/style.css` and asserts the content security policy; the space of one declaration changes no header.

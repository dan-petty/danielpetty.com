# Tasks

## 1. Harden the jobs

Kind: other.

- [x] 1.1 Set the timeouts, `ubuntu-26.04`, `persist-credentials: false` and uv 0.13.10, and add `workflow_dispatch` and the concurrency rule
  - Verification: `$ zizmor --offline .github/` reports no finding
- [x] 1.2 Check the service with the pinned uv
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev ruff check .`
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest`

## 2. Split the image job and add the gate

Kind: other.

- [x] 2.1 Split the image job into `image-event-stream` and `publish-event-stream`, and skip the three check jobs for a push
  - Verification: `$ actionlint`
- [x] 2.2 Add the job `CI gate`, which needs each other job
  - Verification: `$ actionlint`
- [x] 2.3 Run `publish-event-stream` only on `main`, and give each other run the job `image-event-stream`
  - Verification: `$ actionlint`

## 3. Declare the check and describe the workflow

Kind: other.

- [x] 3.1 Declare the required check with Copier
  - Verification: `$ uvx copier@9.19.1 update --vcs-ref=:current: --data required_checks='CI gate' --skip-answered --defaults` changes no file (`git status --short` prints nothing)
- [x] 3.2 Describe the checks and the manual publish in `README.md`
  - Verification: `$ pre-commit run --from-ref origin/main --to-ref HEAD`

## Workflow follow-up

- Pending a person: after the merge, one manual run of `CI Quality Gate` on `main` publishes the tags `main` and `sha-<short>` after both scans pass.
- Pending a person: add the required check `CI gate` to the live ruleset `main` after the check passed on `main` and on each open pull request.

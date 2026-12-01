# Proposal

## Why

`.github/workflows/ci.yml` keeps the job token in three checkouts, sets no job timeout and no concurrency rule, moves with `ubuntu-latest` and the newest uv, gives `packages: write` to a pull request run, has no manual trigger and gives no one result that a ruleset can require (#147).

## What Changes

- Each job with steps has `timeout-minutes` and runs on `ubuntu-26.04`. Each checkout sets `persist-credentials: false`. `setup-uv` installs uv 0.13.10, the version that `services/event-stream/Dockerfile` copies.
- The workflow also runs on `workflow_dispatch`.
- A new push to a pull request cancels the older run of that pull request. Each push run and each manual run has its own concurrency group.
- The job `image-event-stream` runs for a pull request and for a manual run on a branch other than `main`, with `contents: read`. It builds the image and scans it for vulnerabilities and secrets.
- The new job `publish-event-stream` runs for a push and for a manual run on `main`, with `packages: write`. It builds the image, runs both scans on that image, and only then logs in and pushes. It pushes when the run is manual or the change filter of a push is true. The image name and the tags `main` and `sha-<short>` do not change.
- A push does not run `validate-k8s`, `validate-docker-compose` or `test-gallery-page`.
- The new job `CI gate` needs each other job. It fails when a job fails or is cancelled, and it accepts a skip of each job that has a filter on the event or the branch.
- Copier writes `CI gate` into the required checks of `github/repository.yaml`, and `README.md` describes the checks and the manual publish.
- The change alters CI workflows, a settings file and a document. It sets `skip_specs: true`.
- The change fits one pull request.

## Feasibility

- `zizmor --offline .github/` (1.33.1) on the base commit `4202298` reports three `artipacked` findings in `ci.yml`.
- GitHub documents that a newer run of a concurrency group cancels the pending run of that group by default ([workflow syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)).
- The tag v1.3.0 of re-actors/alls-green is the commit `b5b5b37504aa4183270bd3d855c52a67f212be35` (GitHub API, `git/tags`). Its step runs `python`. The [ubuntu-26.04 image](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2604-Readme.md) 20261122.9.1 lists `python-is-python3`, Node.js 24.22.3, Docker Compose 5.1.3, Docker-Buildx 0.39.1 and `make` 4.4.1.
- `docker/metadata-action` at the pinned commit gives `is_default_branch` the value true when the ref names the default branch, so a manual run on `main` sets the tag `main` (`src/meta.ts`).
- `setup-uv` at the pinned commit has the input `version`, and the [github-actions manager of Renovate](https://docs.renovatebot.com/modules/manager/github-actions/) updates it.
- uv 0.13.10 lists a managed Python 3.15.2 download, and with it `uv run --locked --extra dev ruff check .` passes and `pytest` reports 89 passed in `services/event-stream`.
- `copier update --vcs-ref=:current: --data required_checks='CI gate'` of Copier 9.19.1 changes only `.copier-answers.yml` and `github/repository.yaml`, and a second run changes no file.

## Existing Tool Considered

re-actors/alls-green (BSD 3-clause, maintained, v1.3.0 of 2026-08-22) turns the `needs` context into one result. GitHub Actions concurrency gives the cancel rule, and Copier (MIT, maintained) writes the declared required check. The change builds no code and deletes no internal code.

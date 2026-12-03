# Tasks

## 1. Publish the sha tag and promote the tag main in order

Kind: other. Reads: `.github/workflows/ci.yml`. Changes: `.github/workflows/ci.yml`.

- [x] 1.1 In `.github/workflows/ci.yml`, add the job `detect-event-stream`. It runs on `ubuntu-26.04` with `timeout-minutes: 5` and `permissions: contents: read`, and its `if` is `github.event_name != 'pull_request' && github.ref == 'refs/heads/main'`. It checks out with `fetch-depth: 0` and `persist-credentials: false`. On a push it runs `dorny/paths-filter` with the same pinned commit and the same two filters. A shell step writes `publish` to `$GITHUB_OUTPUT`: true on `workflow_dispatch` or when the filter output is `'true'`. Pass event values through `env`. In `publish-event-stream`, set `needs: [test-event-stream, detect-event-stream]` and `if: needs.detect-event-stream.outputs.publish == 'true'`. Add no concurrency to it. Remove its filter step and the step conditions of `Log in to GHCR` and `Push image`. In its `Image metadata` step, keep only `type=sha,format=short`, so the job pushes the `sha-` tag only. Add the job `promote-event-stream` with `needs: [publish-event-stream, detect-event-stream]`, so the `needs` context holds the output of the detect job. Give it `if: needs.detect-event-stream.outputs.publish == 'true'`, `permissions: contents: read, packages: write`, `timeout-minutes: 10`, and `concurrency` with `group: ${{ github.workflow }}-promote-${{ github.ref }}` and `cancel-in-progress: false`. Its steps: check out with `ref: main`, `fetch-depth: 0` and `persist-credentials: false`, so the job reads the head of `main` at run time; set up Docker Buildx; log in to GHCR with the pinned `docker/login-action`. Then one shell step with `id: newest` gets `IMAGE` and `SHA` through `env`. It runs `NEWEST=$(git log -1 --format=%H -- services/event-stream .github/workflows/ci.yml)`. When `docker buildx imagetools inspect "${IMAGE}:sha-${NEWEST:0:7}"` fails, it exits 1 if `NEWEST` equals `SHA`, because the image of the run commit must exist after its publish job. Otherwise it writes `promote=false` to `$GITHUB_OUTPUT`, because the publish of the newer commit still runs and its own promote follows. In the other case it writes `promote=true` and `newest=<NEWEST short sha>`. The last step runs only when `steps.newest.outputs.promote == 'true'` and runs `docker buildx imagetools create --tag "${IMAGE}:main" "${IMAGE}:sha-${NEWEST}"` with the values from `env`. A promote that replaces the pending promote of a newer commit then sets the tag to that newer commit, whose image exists. Add `detect-event-stream` and `promote-event-stream` to `needs` and `allowed-skips` of `ci-gate`. Update the header comments to state the final behavior: each publish pushes its `sha-` tag, one promote at a time sets the tag `main` to the newest service commit of `main`.
  - Verification: `$ uv run devops ci --check --only actionlint,zizmor` passes

## 2. Document the ordered tag promotion

Kind: other. Reads: `README.md`. Changes: `README.md`.

- [x] 2.1 In the section Event Stream Image of `README.md`, add sentences. They say that each publish run pushes the `sha-` tag, and that one promote job at a time sets the tag `main` to the newest commit that changes the service or `.github/workflows/ci.yml`. They say that a push with no such change skips both jobs. They say that a newer push can cancel a pending promote, and that this run then shows a failed `CI gate` while the tag `main` stays correct
  - Verification: `$ grep -n -e "Each publish run pushes the tag" -e "One promote runs at a time" README.md` passes
- [x] 2.2 Edit the section Event Stream Image of `README.md`
  - Verification: `$ grep -n "reads the newest service commit" README.md` passes

## Workflow follow-up

- Pending a person: after the merge, push two commits that change `services/event-stream` 10 seconds apart, then compare the `Digest:` line of `docker buildx imagetools inspect ghcr.io/dan-petty/danielpetty.com/event-stream:main` with the line of the `sha-` tag of the newer commit.
- Pending a person: push three service commits in a row, check that each `sha-` tag shows a manifest, and check that the tag `main` names the third.
- Pending a person: push a change to `README.md` right after a service push, and check that the `sha-` tag of the service commit shows a manifest.

## Criteria

- Group 1: After two close pushes that both publish, the tag `main` names the image of the newer commit.
- Group 1: No publish of a changed service is lost.
- Group 1: The workflow passes the `actionlint` version that the lint check of the repository runs.

# Proposal

## Why

Issue #149: the tag `main` can move back to an older image, because two push runs of `main` publish at the same time, and Argo CD Image Updater follows that tag.

## What Changes

- Add the job `detect-event-stream` to `.github/workflows/ci.yml`. It runs the change filter and outputs `publish`.
- Change `publish-event-stream` so it runs only when `publish` is true, has no concurrency group and pushes only the `sha-` tag. Each changed service commit gets its image, and no publish is cancelled.
- Add the job `promote-event-stream` with `needs` of both `publish-event-stream` and `detect-event-stream`, a job-level `concurrency` group and `cancel-in-progress: false`. When it runs, it reads the newest commit of `main` that changes the service or the workflow file, and it copies the `sha-` image of that commit to the tag `main` with `docker buildx imagetools create`.
- Add `detect-event-stream` and `promote-event-stream` to `needs` and to `allowed-skips` of `ci-gate`.
- Edit the section Event Stream Image of `README.md` to say that publish runs set the `sha-` tag, and that one promote job at a time sets the tag `main` to the newest service commit.
- The change has no spec delta: it changes only a workflow and a document, and `actionlint` and `zizmor` prove the workflow.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Code: `.github/workflows/ci.yml`
- Documents: `README.md`

## Feasibility

- Premise confirmed with the context code of `.github/workflows/ci.yml`: `.github/workflows/ci.yml:20:concurrency:` is the only concurrency block, and it gives each push run its own group with `github.run_id`. The publish jobs of two push runs can overlap.
- Probe line, word for word: `The path `.github/workflows/ci.yml` is a file of the staging commit.`
- Probe line, word for word: `The path `mise.toml` is no file of the staging commit. No commit in the history deleted or renamed it.` The version `actionlint` 1.7.12 is therefore not checked here: not checked. The plan runs the `actionlint` of the runner.
- The issue calls the publishing job `image-event-stream`, but that job is the build-only job for pull requests. The job `publish-event-stream` publishes, so the plan changes it.
- Answer to the review finding on the promote race: the promote job does not promote its own commit. When it runs, it reads the newest commit of `main` that changes `services/event-stream` or `.github/workflows/ci.yml`, and it promotes the `sha-` image of that commit. Suppose the pending promote of the newest commit C is replaced by the promote of an older commit B. B entered the group after C, so the publish of C had finished and its `sha-` image exists. B reads C as the newest commit and sets the tag `main` to C. If the newest commit has no image yet, its publish still runs, and its own promote comes later, so the job skips the tag.
- A promote job never fails the tag order: a running promote is never cancelled (`cancel-in-progress: false`), and each later promote reads the newest commit again. The one-pending-run rule of GitHub comes from the issue text and was not checked against GitHub documents in this run: not checked.
- The publish job stays out of any group. Each changed service commit builds and pushes its own `sha-` image, and nothing cancels it.
- Known effect: a cancelled pending promote makes `ci-gate` of that push run fail, because `alls-green` fails on a cancelled job. The tag `main` stays correct. The README says so.
- Edge case: on a manual run on `main` whose commit is not the newest service commit, the tag `main` goes to the newest service commit, and this run's `sha-` image stays published. A manual run whose own image is missing fails the job.
- The promote job calls `git log` and `docker buildx imagetools inspect` and `create`. Precondition: a checkout of the repository with full history, a client of a service (the registry of ghcr.io) with a login by the job token, and a network. These programs run on the GitHub hosted runner. `docker` is NOT_IN_RUNNER in the pod of this Job (the image holds no Docker engine), so no group runs it: a person checks the tags after the merge.
- The first check of the implementation is `uv run devops ci --check --only actionlint,zizmor`. `actionlint` and `zizmor` are in the runner tools list. Precondition: a checkout of the repository. It needs no network and no client.
- The key `queue` is not used: the issue quotes `unexpected key "queue" for "concurrency" section` from `actionlint` 1.7.12. This was not run here, and the plan adds no `queue` key.
- The context `overlaps` lists the open pull request #148 as changing `.github/workflows/ci.yml` too, so the two plans overlap on that file.
- No constant of the staged tree is relied on.

## Existing Tool Considered

GitHub Actions job-level `concurrency` with `cancel-in-progress: false`, `dorny/paths-filter`, `git log` and `docker buildx imagetools create` of the runner cover the need. The change builds no own code and deletes no internal code.

## Dependencies

- #148: open pull request that changes `.github/workflows/ci.yml`, the same path as this plan; merge order must be set so one rebases on the other.

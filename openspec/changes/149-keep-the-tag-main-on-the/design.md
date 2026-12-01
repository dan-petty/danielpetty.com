# Design

## Decisions

- **Push only the `sha-` tag in `publish-event-stream`, with no concurrency group, and set the tag `main` in a separate job `promote-event-stream`.**: No publish job waits in a group, so GitHub cancels none of them. Each changed service commit keeps its `sha-` image.
- **Put `concurrency` on `promote-event-stream` with group `${{ github.workflow }}-promote-${{ github.ref }}` and `cancel-in-progress: false`.**: The tag moves one run at a time, so two runs never race on the tag.
- **Make the promote job read the newest service commit of `main` when it runs, and promote the `sha-` image of that commit, not the image of its own commit.**: A group orders jobs by entry time, and GitHub replaces a pending job. A promote that replaces the pending promote of the newest commit then sets the tag to that newest commit, so the replacement loses nothing.
- **Read the newest service commit with `git log -1 --format=%H -- services/event-stream .github/workflows/ci.yml` after a checkout of `main` with `fetch-depth: 0`.**: One command gives the newest commit that changes the service or the workflow. A later docs push does not change it, so a docs push never blocks the tag.
- **Skip the tag when the `sha-` image of the newest commit does not exist and the newest commit is not the run commit. Fail the job when the image of the run commit is missing.**: A missing image of a newer commit means its publish still runs, and its own promote follows. The image of the run commit exists after its publish job, so a missing one is a real fault.
- **Copy the image with `docker buildx imagetools create --tag "${IMAGE}:main" "${IMAGE}:sha-${NEWEST:0:7}"`.**: The command moves the tag to the same manifest list, so the digest of `main` equals the digest of the `sha-` tag and the attestations stay. The 7 characters match `type=sha,format=short`.
- **Pass the commit, the image name and the event name through `env` to the shell steps. The promote job gets `contents: read` and `packages: write`.**: The registry copy needs a write token. Values in `env` avoid the template injection that `zizmor` flags.
- **Give `promote-event-stream` the `needs` list `[publish-event-stream, detect-event-stream]`.**: The `needs` context holds direct dependencies only. The `if` of the promote job reads an output of `detect-event-stream`, so the job must name it.
- **Move the change filter to a new job `detect-event-stream`, and make the publish job read its output `publish` in its `if`. The output is true on a manual run on `main`, and on a push that changes the service folder or `.github/workflows/ci.yml`.**: A job `if` cannot read a step output. A push with no service change then skips the publish and promote jobs, and the publish rule stays the same.
- **Add `detect-event-stream` and `promote-event-stream` to `needs` and `allowed-skips` of `ci-gate`.**: A failed job must fail the gate, and a skipped job on a pull request must pass it.
- **Use the keys `group` and `cancel-in-progress` only.**: `actionlint` rejects the key `queue`.

## Rejected alternatives

- **Promote the image of the run commit and guard the tag with the compare API against newer service commits.**: A pending promote of the newest commit C can be replaced by the promote of an older commit B. B then skips the tag because C changed the service, and nothing sets the tag to C. The group has one pending slot per group.
- **Put the publish job in a job-level group with cancel-in-progress false.**: GitHub keeps one pending job per group, so a third close push cancels the pending publish of the second push and its `sha-` image is never made.
- **Workflow-level concurrency with cancel-in-progress false.**: A no-change push would still enter the group and replace the pending publish of an earlier push; `.github/workflows/ci.yml:20:concurrency:` is the workflow-level block today.
- **Workflow-level or job-level concurrency with cancel-in-progress true.**: The newer run cancels the running older publish, and the issue says a cancelled publish is lost when the change filter of the next push is false.
- **A concurrency group with `queue: max`.**: The issue quotes `unexpected key "queue" for "concurrency" section` from `actionlint` 1.7.12.
- **Keep the filter as a step in the publish job.**: The job `if` cannot read a step output, so a no-change push would still enter the group; the step `Detect event-stream changes` is in `publish-event-stream` today.

## Security

The change touches the workflow that holds a token with `packages: write`. No new secret and no new host cross a trust boundary. The promote job calls ghcr.io with the job token. The detect job gets `contents: read` only and keeps `persist-credentials: false`. The shell steps read the commit, the event and the image name through `env`, never through an inline expression in `run`. A person must confirm both and that `uv run devops ci --check --only actionlint,zizmor` passes. If a rule breaks, `zizmor` fails on a template injection or a broad permission, and `actionlint` fails on a bad key.

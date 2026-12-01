# Design

## Decisions

- **A push run and a manual run each get their own concurrency group, from `github.run_id`.** Each publish run then starts, also when a newer push arrives. Only the group of a pull request, from `github.ref`, cancels an older run.
- **Two image jobs.** The permissions of a job are fixed text, so the pull request job and the publish job are separate. Each job builds and scans on its own runner, and the publish job scans the image that it built before it logs in.
- **The check jobs skip a push.** The repository is private, so each job uses billed minutes. `test-event-stream` still runs for a push, because the publish job needs it.
- **`allowed-skips` is one list of each job with an event filter.** An image job also skips when `test-event-stream` fails, and that failure fails the gate.
- **A person adds `CI gate` to the live ruleset.** `github/repository.yaml` declares it. Each open pull request must report the check before the ruleset requires it.

## Risks

- A push to `main` runs no K8s, Docker Compose or gallery page check. The ruleset does not require a branch to be current, so the merged tree can differ from the tree that the pull request checked. A manual run on `main` runs each check.
- Two push runs can publish at the same time, and the run that ends last sets the tag `main`.

## Rejected alternatives

- **One concurrency group for `main` with `cancel-in-progress: false`.** GitHub cancels the pending run of a group when a newer run queues. A cancelled push run loses its publish, because the change filter of the next push sees only the files of that next push.
- **One concurrency group with `queue: max`.** It keeps up to 100 pending runs and runs them one at a time. A publish then waits for each older run. This change keeps the parallel push runs of the base commit.
- **One image job with `packages: write` set by an expression.** `actionlint` 1.17.1 rejects an expression as the value of a permission: the values are `read`, `write` and `none`.
- **YAML anchors for the build and scan steps of the two image jobs.** The [zizmor documentation](https://docs.zizmor.sh/usage/#yaml-anchors) calls its anchor support beta. Renovate moves the pins of both copies in one group.
- **A composite action for these steps.** It adds a second file that holds the build and scan rules of one workflow, for two callers in the same file.
- **Keep `ubuntu-latest`.** The label moves to a new image with no commit in the repository.

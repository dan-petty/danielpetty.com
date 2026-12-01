# Design

## Decisions

- **A push run and a manual run each get their own concurrency group, from `github.run_id`.** Each publish run then starts, also when a newer push arrives. Only the group of a pull request, from `github.ref`, cancels an older run.
- **Two image jobs.** The permissions of a job are fixed text, so the job that can push is a separate job. `publish-event-stream` runs only for a push or a manual run on `main`. Each other run, also a manual run on a different branch, runs `image-event-stream` with `contents: read`. Each job builds and scans on its own runner, and the publish job scans the image that it built before it logs in.
- **The check jobs skip a push.** The repository is private, so each job uses billed minutes. In run 46544642520 the three jobs took 22, 59 and 9 seconds, which are three billed minutes for each merge. `main` got 59 commits from 2026-11-24 to 2026-11-30, so the checks of a push add about 25 billed minutes a day. Each pull request run [checks the merge commit](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request) of its head and `main`, so the next pull request run shows a break of `main`. `test-event-stream` still runs for a push, because the publish job needs it, and each published image passes both scans.
- **`allowed-skips` is one list of each job with a filter on the event or the branch.** An image job also skips when `test-event-stream` fails, and that failure fails the gate.
- **A person adds `CI gate` to the live ruleset.** `github/repository.yaml` declares it. Each open pull request must report the check before the ruleset requires it.

## Risks

- A push to `main` runs no K8s, Docker Compose or gallery page check. The ruleset does not require a branch to be current, so two pull requests can break `main` together. Argo CD synchronizes `k8s/` from `main` before a run reports that break. A check of the push would report the break, but it would not stop that sync. A manual run on `main` runs each check.
- Two push runs can publish at the same time, and the run that ends last sets the tag `main`.

## Rejected alternatives

- **One concurrency group for `main` with `cancel-in-progress: false`.** GitHub cancels the pending run of a group when a newer run queues. A cancelled push run loses its publish, because the change filter of the next push sees only the files of that next push.
- **One concurrency group with `queue: max`.** It keeps up to 100 pending runs and runs them one at a time. `actionlint` 1.7.12, the version in `mise.toml` of dan-petty/github-workflows, rejects the key `queue`. This change keeps the parallel push runs of the base commit, and #149 holds the order of two publish runs.
- **One image job with `packages: write` set by an expression.** `actionlint` 1.17.1 rejects an expression as the value of a permission: the values are `read`, `write` and `none`.
- **YAML anchors for the build and scan steps of the two image jobs.** The [zizmor documentation](https://docs.zizmor.sh/usage/#yaml-anchors) calls its anchor support beta. Renovate moves the pins of both copies in one group.
- **A composite action for these steps.** It adds a second file that holds the build and scan rules of one workflow, for two callers in the same file.
- **A strict required status check.** Each merge then makes each open pull request out of date, and each one needs a new run before its merge. That uses more minutes than the checks of a push.
- **A merge queue.** GitHub [gives it](https://github.com/github/docs/blob/main/data/reusables/gated-features/merge-queue.md) only to repositories that an organization owns.
- **A publish job for each event but a pull request.** A manual run on a different branch then holds `packages: write` and pushes nothing.
- **Keep `ubuntu-latest`.** The label moves to a new image with no commit in the repository.

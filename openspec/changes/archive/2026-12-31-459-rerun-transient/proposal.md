# Proposal: #459

## Why
A check of a pull request can fail for a cause outside the change, and someone then starts the job again (#459). In the logs of 2026-12-16 to 2026-12-30, 2 of the 6 failed first attempts of this repository had only temporary causes.

## What Changes
- `.github/workflows/rerun-transient.yml` calls the reusable workflow `rerun-transient.yml` of dan-petty/github-workflows for `CI Quality Gate`, `PR Title`, `Pre-commit` and `Private-data guard`.
- That workflow runs the failed jobs again, one time, when the log of each failed job shows a temporary cause. It leaves a failed test as it is, it writes one comment on the pull request, and it changes no code.

The change adds a CI workflow and alters no behavior that a consumer observes, so it has no spec delta. It fits one pull request.

## Capabilities
None: no spec changes.

## Impact
The new workflow and `README.md`. The jobs that publish the image run only on `main`, and the new job reruns only a run of a pull request.

## Feasibility
- The counts come from the released script: `rerun-transient.sh --classify` of github-workflows v0.30.0 on the saved log of each failed job.
- GitHub starts a `workflow_run` workflow from the default branch only, so its first live run comes after the merge.

## Existing Tool Considered
The reusable workflow of dan-petty/github-workflows, which this change uses. GitHub has no setting that runs a failed job again by itself.

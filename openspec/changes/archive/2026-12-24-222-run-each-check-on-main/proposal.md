# Proposal: #222

## Why

The jobs `validate-k8s`, `validate-docker-compose` and `test-gallery-page` of `.github/workflows/ci.yml` skipped a push to `main` (#222). The only reason was the cost of runner minutes in a private repository. The repository is public, and GitHub gives its standard runners at no cost to a public repository. The skip left `main` with no check of the merged commit: a branch that is behind `main` can merge, so two pull requests can break `main` together, and only the next pull request run showed the break.

## What Changes

- `.github/workflows/ci.yml`: the three jobs have no condition on the event, so they run on a push to `main` also.
- `.github/workflows/ci.yml`: `allowed-skips` of the job `CI gate` does not name the three jobs, so a skip of one of them fails the gate.
- The comments of the workflow and the section "CI Checks" of `README.md` describe this behavior.
- The change alters no behavior that a visitor of the site observes: it edits a CI workflow and its documentation. It sets `skip_specs: true`.
- The change fits one pull request.

## Capabilities

None. The change has no spec delta.

## Impact

- Each push to `main` starts four more runner jobs: two of `validate-k8s`, and one each of the other two. They run in parallel and took 73, 75, 35 and 4 seconds in the pull request run 51668078786.
- The push run reports a break of `main`. It does not stop Argo CD, which synchronizes `k8s/` from `main` and does not wait for a run.
- The workflow file is in the path filter of the publish job, so the merge of this change publishes one new build of the event stream image.

## Feasibility

- `devops gh api repos/dan-petty/danielpetty.com --jq .visibility` prints `public`.
- The [GitHub documentation](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) says that the standard runners are free and unlimited on public repositories. The jobs run on `ubuntu-26.04`, a standard runner. `k8s-validate.yml` of dan-petty/github-workflows v0.24.0 selects the same label when the caller gives no `runs-on`, and it has no condition on the event.
- The script of `re-actors/alls-green` at the pinned commit, with the results of a push run and one of the three jobs as `skipped`, exits 0 with the old `allowed-skips` and 1 with the new one. With the usual skips of a push and of a pull request it exits 0.

## Existing Tool Considered

GitHub Actions runs the workflow on a push to `main`, and `re-actors/alls-green` (BSD-3-Clause, maintained) gives the gate result. The change removes three conditions and three allowed skips. It builds no code and deletes no other internal code.

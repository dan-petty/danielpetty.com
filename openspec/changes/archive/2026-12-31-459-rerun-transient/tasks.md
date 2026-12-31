# Tasks

## 1. Call the reusable workflow

Kind: workflows. Changes: `.github/workflows/rerun-transient.yml` and `README.md`.

- [x] 1.1 Call `rerun-transient.yml` at the commit of the release v0.30.0 for `CI Quality Gate`, `PR Title`, `Pre-commit` and `Private-data guard`
  - Verification: `$ zizmor --offline .github/workflows/rerun-transient.yml`
- [x] 1.2 Name the workflow in `README.md`
  - Verification: `$ grep -n 'rerun-transient.yml' README.md`

## 2. Archive the change

- [x] 2.1 Archive the change in the last commit of the pull request
  - Verification: `$ ls openspec/changes/archive | grep -- -459-rerun-transient`

## Workflow follow-up

- Pending an agent: after the merge, read the log of `Rerun transient` for the first failed run of a pull request. The check passes when the log names the decision and its cause.

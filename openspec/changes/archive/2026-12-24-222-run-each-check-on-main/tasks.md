# Tasks

## 1. Run the checks on a push to main

Kind: workflow. Changes: `.github/workflows/ci.yml`.

- [x] 1.1 Remove the condition on the event from the three jobs.
  - Verification: `$ yq '[.jobs["validate-k8s"], .jobs["validate-docker-compose"], .jobs["test-gallery-page"]] | map(has("if")) | any' .github/workflows/ci.yml` prints `false`
- [x] 1.2 Remove the three jobs from `allowed-skips` of the job `CI gate`.
  - Verification: `$ yq '.jobs["ci-gate"].steps[0].with["allowed-skips"]' .github/workflows/ci.yml | grep -c -E 'validate-k8s|validate-docker-compose|test-gallery-page'` prints `0`
- [x] 1.3 Confirm that the workflow passes its linters.
  - Verification: `$ actionlint .github/workflows/ci.yml && zizmor --offline .github/workflows/ci.yml` exits 0 with no finding

## 2. Documents

Kind: documents. Changes: the comments of `.github/workflows/ci.yml`, `README.md`.

- [x] 2.1 Describe the checks of a push, with no cost reason.
  - Verification: `$ grep -n -E 'billed|repository is private' .github/workflows/ci.yml README.md` prints no line
  - Verification: `$ grep -c -F 'runs the K8s, Docker Compose and gallery page checks' README.md` prints `1`

## Workflow follow-up

- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.
- Pending an agent: after the merge, read the newest push run of `ci.yml` on `main`. The jobs `Validate K8s / Validate`, `Validate Docker Compose Config`, `Test Gallery Page Logic` and `CI gate` must each show the conclusion `success`.

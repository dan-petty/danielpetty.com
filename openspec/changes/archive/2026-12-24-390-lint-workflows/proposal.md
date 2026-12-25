# Proposal: lint the workflows and the shell scripts

## Why

No check runs actionlint, shellcheck, zizmor or the validator of the Renovate config on this repository (#390). CodeQL scans the workflows, and the hooks check the syntax of the YAML and JSON files, but no linter reads the two shell scripts. `ci.yml` publishes an image with `packages: write`. dan-petty/github-workflows#21 made the shared lint for repositories that had none, but this repository does not call it.

## What Changes

- A job of `ci.yml` calls the reusable workflow `lint.yml` of dan-petty/github-workflows: actionlint, shellcheck, zizmor and the validator of the Renovate config. `CI gate` waits for it. It also runs on a push to `main`, like the K8s, Compose and gallery checks (#386).
- `README.md` names the job.

Only the CI changes, so no spec changes. The change fits one pull request.

## Impact

- `.github/workflows/ci.yml`, `README.md`
- Each pull request and each push to `main` runs one more job of about one minute. The required check stays `CI gate`.
- The merge changes `ci.yml`, so the push to `main` publishes the event-stream image again and moves its tag `main`.

## Feasibility

- The linters give no finding on this repository today: actionlint 1.17.1, shellcheck 0.11.0, `zizmor --offline .github/` 1.33.1 and `renovate-config-validator --strict` 45.51.0. The shared lint takes the newest version of the validator, so a new release of Renovate can fail the job.
- On a copy with a shell error and a template injection, the shared linters found both. The hooks of today passed that copy.
- The job did not run on GitHub.

## Existing Tool Considered

The reusable workflow exists and runs four open linters. The change adds no tool and no settings file, and it deletes no internal code.

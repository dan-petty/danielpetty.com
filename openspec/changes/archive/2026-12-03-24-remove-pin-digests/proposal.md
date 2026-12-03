# Proposal: #24

## Why

`.github/renovate.json` sets `pinDigests: true` at the top level. The Dependency Dashboard (#24) holds the branch `renovate/pin-dependencies` in Awaiting Schedule: it pins `https://github.com/dan-petty/github-workflows.git` (the `_commit` of the copier template) and `pre-commit/pre-commit-hooks` (a `rev` of the pre-commit config). The preset `renovate/base` of dan-petty/infra already sets `pinDigests: true` for the managers `github-actions` and `dockerfile`, and sets it to `false` for the `uses-with` inputs of actions. The top-level value in this repository widens that choice to each other manager, with no reason on record. A digest pin of a copier `_commit` is a risk that nobody checked.

## What Changes

- `.github/renovate.json` no longer sets `pinDigests`. The preset decides which manager pins a digest.
- Each pin that exists keeps its updates: Renovate moves a digest that a file already holds, whatever the value of `pinDigests`. The images of `docker-compose.yml` and `services/event-stream/Dockerfile`, the devcontainer image and the action references already carry a digest.
- The change alters no behavior that a consumer of the site observes: it changes a Renovate settings file. It sets `skip_specs: true`.
- The change fits one pull request.

## Impact

- The branch `renovate/pin-dependencies` has no update to hold, so Renovate drops it. The merge closes the Dependency Dashboard #24. Renovate owns it and opens a new dashboard issue at its next run.
- A new image in `docker-compose.yml` gets no automatic digest pin from the managers `docker-compose` and `devcontainer`, because the preset does not list them. Each such image carries its digest today.

## Feasibility

- A lookup dry run of Renovate 45.12.1 (`renovate --platform=local`, `RENOVATE_DRY_RUN=lookup`, the image `ghcr.io/renovatebot/renovate`) on `.copier-answers.yml` and `.pre-commit-config.yaml` plans one `pinDigest` update on the branch `renovate/pin-dependencies` with the old file. With this change it plans none.
- `renovate-config-validator --strict .github/renovate.json` of the same Renovate version reports `Config validated successfully`, before and after the change.

## Existing Tool Considered

`renovate-config-validator` and the lookup dry run of Renovate (AGPL-3.0, maintained) check the change. The change builds no code and deletes no internal code.

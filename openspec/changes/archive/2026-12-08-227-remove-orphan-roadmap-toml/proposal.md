# Proposal: #227

## Why

Issue #227 (tracking cleanup from dan-petty/devops-cli#3753): this repository still holds the orphan `.github/roadmap.toml` at `HEAD`, which describes the deleted project board and says every runner reads it even though `.github/labels.yml` and `status/*` labels replaced it.

## What Changes

- Remove `.github/roadmap.toml` with `git rm`.
- The change deletes an unused configuration file and alters no observable site behavior. It sets `skip_specs: true`. It fits one pull request.

## Capabilities

None. The change has no spec delta.

## Impact

- Removes misleading configuration while keeping `.github/labels.yml` and CI checks intact.

## Feasibility

Verified `.github/roadmap.toml` is present on `origin/main` with zero references across the repository (`rg "roadmap\.toml"` returned no hits), and `dan-petty/devops-cli` PR #2435 removed all code reading it (ADR 0016).

## Existing Tool Considered

Git (GPL-2.0) removes the tracked file via `git rm .github/roadmap.toml` with full history intact. No code is built and no internal code is deleted.

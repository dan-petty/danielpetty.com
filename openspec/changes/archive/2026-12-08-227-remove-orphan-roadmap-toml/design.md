# Design

## Decisions

- Remove `.github/roadmap.toml` directly via `git rm` on a topic branch from `origin/main` in one pull request that closes `#227`.

## Rejected alternatives

- Adding deletion logic in `devops repos onboard`: `devops repos onboard` operates via GitHub API without a working tree and would add one-time dead code after the cleanup.
- Copier template migration: Copier disables migrations by default and fails with `UnsafeTemplateError` without explicit template trust (`https://copier.readthedocs.io/en/stable/configuring/#unsafe`).

# Design

## Decisions

- Disable the update of the dependency type `requires-python` for the manager `pep621` with one `packageRules` entry in `.github/renovate.json`. The entry has a `description` that states why, so a later reader does not remove it.
- Keep the rule in this repository. The shared preset can hold the same rule for each repository, but that is a change in another repository and it needs its own issue.

## Rejected alternatives

- Pin `.python-version` to `3.15.3`: uv has no managed 3.15.3 build, so the pin fails the check in the same way, and it moves the failure to each later patch release.
- Ignore only the dependency `python` with `matchPackageNames`: Renovate also reads the `python` Docker image, which this repository must keep updated. The `matchDepTypes` value `requires-python` limits the rule to the field.
- Add a check or script that rejects a bump of the field: this builds custom code for a problem that the Renovate option `enabled` solves with no code.

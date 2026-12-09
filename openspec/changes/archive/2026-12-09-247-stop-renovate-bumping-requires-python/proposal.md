# Proposal: #247

## Why

Issue #247: Renovate raised `requires-python` in `services/event-stream/pyproject.toml` from `>=3.15.2` to `>=3.15.3` (#243). The check "Test & Lint Event Stream Service" failed on that update. The file `services/event-stream/.python-version` names only `3.15`, and uv has no managed 3.15.3 build, so uv chose 3.15.2 and the new lower bound refused it. The shared Renovate preset sets `rangeStrategy` to `bump`, so each later Python patch release repeats the failure.

## What Changes

- Add one `packageRules` entry to `.github/renovate.json`. It matches the manager `pep621` and the dependency type `requires-python`, and sets `enabled` to `false`. Renovate then keeps the field as it is and closes #243 by itself.
- The field `requires-python` names the oldest supported Python and does not pin a release. The Docker image `python:3.15-slim` and the `.python-version` file name the Python of the service, and Renovate keeps updating both.
- The change alters no behavior that a consumer observes. It edits one Renovate configuration file. It sets `skip_specs: true`. It fits one pull request.

## Capabilities

None. The change has no spec delta.

## Impact

- Renovate no longer raises the lower bound of `requires-python` in any `pyproject.toml` of this repository, so the check of the event-stream service stays green on each Python patch release.
- Other repositories that extend the shared preset can have the same problem. A rule in the shared preset is a separate change in another repository.

## Feasibility

The premise was confirmed with command output:

- The failed check of #243 prints: `The Python request from .python-version resolved to Python 3.15.2, which is incompatible with the project's Python requirement: >=3.15.3 (from project.requires-python)`.
- `services/event-stream/.python-version` holds `3.15`, and `services/event-stream/pyproject.toml` holds `requires-python = ">=3.15.2"`.
- A local Renovate dry run (`renovate --platform=local --dry-run=lookup`) on `services/event-stream/pyproject.toml` lists the `python` dependency with `depType` `requires-python`. On `origin/main` it has no `skipReason` and Renovate tries a lookup. With the new rule it has `skipReason: disabled`.
- The Renovate documentation lists `matchManagers`, `matchDepTypes` and `enabled` as `packageRules` options, and `requires-python` as a `depType` of the `pep621` manager.

## Existing Tool Considered

The built-in `packageRules` option of Renovate (AGPL-3.0, maintained) covers the need with 10 lines of JSON. No code is built and no internal code is deleted. A custom check or script would cost more than 5,000 tokens and 1 hour to build, keep and fix, and it would fix nothing that this rule does not fix.

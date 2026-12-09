# Tasks

## 1. Stop the requires-python update

Kind: manifests.

- [x] 1.1 Add the `packageRules` entry that disables the `pep621` dependency type `requires-python` to `.github/renovate.json`
  - Verification: `$ git diff --name-status origin/main...HEAD -- .github/renovate.json` outputs `M\t.github/renovate.json`
- [x] 1.2 Confirm that Renovate accepts the file
  - Verification: `$ renovate-config-validator .github/renovate.json` exits 0
- [x] 1.3 Confirm that Renovate skips the field and still reads the other dependencies
  - Verification: `$ renovate --platform=local --dry-run=lookup` lists the `python` dependency of `services/event-stream/pyproject.toml` with `skipReason: disabled`
- [x] 1.4 Confirm that the repository checks pass for the file
  - Verification: `$ pre-commit run --files .github/renovate.json` exits 0

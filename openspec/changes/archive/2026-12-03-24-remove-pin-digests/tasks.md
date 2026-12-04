# Tasks

## 1. Leave the digest pins to the preset

Kind: settings.

- [x] 1.1 Remove the top-level `pinDigests` from `.github/renovate.json`
  - Verification: `$ renovate-config-validator --strict .github/renovate.json` reports `Config validated successfully`, and a lookup dry run (`RENOVATE_DRY_RUN=lookup renovate --platform=local`) plans no `pinDigest` update on `renovate/pin-dependencies`

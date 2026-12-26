# Tasks

## 1. Call the shared lint

Kind: CI. Changes: `.github/workflows/ci.yml`.

- [x] 1.1 The job calls `lint.yml` at the commit of the release that `ci.yml` pins already, with `contents: read` only
  - Verification: `$ actionlint`
  - Verification: `$ zizmor --offline .github/`
- [x] 1.2 `CI gate` needs the job
  - Verification: `$ grep -n 'lint-workflows' .github/workflows/ci.yml`
- [x] 1.3 The files of the repository pass the linters
  - Verification: `$ git ls-files -z '*.sh' | xargs -0 -r shellcheck`
  - Verification: `$ renovate-config-validator --strict`

## 2. Document the job

Kind: documents. Changes: `README.md`.

- [x] 2.1 The section "CI Checks" of `README.md` names the job
  - Verification: `$ grep -n 'shared lint' README.md`

# Tasks

## 1. Remove the orphan configuration

Kind: deletion.

- [x] 1.1 Delete `.github/roadmap.toml` with `git rm .github/roadmap.toml`
  - Verification: `$ git diff --name-status origin/main...HEAD -- .github/roadmap.toml` outputs `D\t.github/roadmap.toml`
- [x] 1.2 Confirm no remaining references to `roadmap.toml` in the repository
  - Verification: `$ git grep -F "roadmap.toml"` exits 1 with no matches

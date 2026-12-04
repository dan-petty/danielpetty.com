# Tasks

## 1. Fix the text of #196

Kind: documents.

- [x] 1.1 Replace the person sentence of `AGENTS.md` and the file `openspec/config.yaml` with the template text
  - Verification: `$ diff openspec/config.yaml <(git show origin/main:templates/repository/openspec/config.yaml)` on a checkout of dan-petty/github-workflows prints nothing
- [x] 1.2 Set the limit to 1 retry and name the second agent in the spec `pixelfed-settings`, the change 109 and `README.md`
  - Verification: `$ git grep -n -i -E "2 (failed )?(attempts|retries)|third attempt" -- . ':!openspec/changes/archive' ':!openspec/changes/197*'` prints nothing
- [x] 1.3 Add the count command and the rule of the revoke retry to `README.md`
  - Verification: `$ git grep -n "oauth_access_tokens" README.md` prints the count command and the revoke command

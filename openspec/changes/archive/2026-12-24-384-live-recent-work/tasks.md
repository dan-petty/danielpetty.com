# Tasks

## 1. The list of recent work

Kind: behavior.

- [x] 1.1 Write the tests of the script (good data, malformed items and each failure) and of the HTML.
  - Verification: `$ make test-front-page`
- [x] 1.2 Write `site/assets/live.js`, the block of the page and its styles, and permit the feed in the policy.
  - Verification: `$ uv run --directory services/event-stream --extra dev pytest -q tests/test_front_page.py`

## 2. Checks and documents

Kind: workflow and documents.

- [x] 2.1 Run the Node test in the CI job of the page scripts.
  - Verification: `$ actionlint .github/workflows/ci.yml`
- [x] 2.2 Describe the script, the policy and the failures in the README.
  - Verification: `$ grep -n 'live.js' README.md`

## Workflow follow-up

- #355 covers a browser run in CI.
- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.

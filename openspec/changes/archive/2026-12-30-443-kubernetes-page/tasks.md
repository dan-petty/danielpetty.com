# Tasks

## 1. The service page

Kind: behavior.

- [x] 1.1 Add the page to the tests of the service pages.
  - Verification: `$ uv run --directory services/event-stream --extra dev pytest -q tests/test_front_page.py`
- [x] 1.2 Write the page, its link and its entry in the sitemap.
  - Verification: `$ grep -c 'kubernetes.html' site/index.html site/sitemap.xml`
- [x] 1.3 Name the page in the README.
  - Verification: `$ grep -n 'kubernetes.html' README.md`

## Workflow follow-up

- #443 has the page for GitLab.
- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.

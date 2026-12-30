# Tasks

## 1. The service page

Kind: behavior.

- [x] 1.1 Write the tests of the sections, the search data, the sitemap and the link from the front page.
  - Verification: `$ uv run --directory services/event-stream --extra dev pytest -q tests/test_front_page.py`
- [x] 1.2 Write the page, its link and its entry in the sitemap.
  - Verification: `$ grep -c 'devsecops.html' site/index.html site/sitemap.xml`
- [x] 1.3 Name the page in the README.
  - Verification: `$ grep -n 'devsecops.html' README.md`

## Workflow follow-up

- #443 has the pages for Kubernetes and for GitLab.
- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.

# Tasks

## 1. The section and the titles

Kind: behavior.

- [x] 1.1 Write the tests of the section, its link in the menu, the first line and the three titles.
  - Verification: `$ uv run --directory services/event-stream --extra dev pytest -q tests/test_front_page.py`
- [x] 1.2 Write the section, its menu item, the titles, the description and the first line.
  - Verification: `$ grep -c 'DevSecOps engineer and cloud consultant' site/index.html`

## Workflow follow-up

- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.

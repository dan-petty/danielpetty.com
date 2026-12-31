# Tasks

## 1. The wording

Kind: behavior.

- [x] 1.1 Write the test that finds no first person on each page, and change the test of the services section.
  - Verification: `$ uv run --directory services/event-stream --extra dev pytest -q tests/test_front_page.py`
- [x] 1.2 Change the wording of the four pages.
  - Verification: `$ grep -c 'Independent consult' site/index.html site/devsecops.html site/kubernetes.html site/gitlab.html`

## Workflow follow-up

- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.

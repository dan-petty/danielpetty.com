# Tasks

## 1. The state of the feed

Kind: behavior.

- [x] 1.1 Write the browser tests of the three marks, of a browser with no `EventSource`, and of a failed first load.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_pages_browser.py`
- [x] 1.2 Write the marks and the notice in the template, and show them in `app.js`.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_pages_browser.py -k "mark or first_load"`

## 2. The report link

Kind: behavior.

- [x] 2.1 Write the tests of the link of each page.
  - Verification: `$ uv run --directory services/event-stream pytest -q -k report_link`
- [x] 2.2 Write the link in the footer of each page.
  - Verification: `$ uv run --directory services/event-stream pytest -q -k report_link`

## 3. The design base

Kind: data.

- [x] 3.1 Write the files of devops-cli 0.456.5 in the three copies, and delete the rules of `gallery.css` that the base has now.
  - Verification: `$ devops design export --check --out site/assets/design`
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_design_base.py`

## 4. The documents

Kind: documents.

- [x] 4.1 Describe the marks, the report link and the font files of the export in the README files.
  - Verification: `$ grep -in "report a mistake" README.md services/event-stream/README.md`

## Workflow follow-up

- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.

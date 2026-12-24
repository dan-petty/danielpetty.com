## 1. Front page

Kind: behavior.

- [x] 1.1 Write the tests of the links, the policy, the styles, the first section and the preview tags.
  - Verification: `$ uv run --directory services/event-stream --extra dev pytest -q tests/test_front_page.py`
- [x] 1.2 Export the design base with its fonts, and write the two pages, the style sheet, the preview image, the icon and the files for search engines.
  - Verification: `$ devops design export --check --out site/assets/design`

## 2. Publish the folder

Kind: workflow and documents.

- [x] 2.1 Give the Pages workflow the folder `site/` and its trigger path.
  - Verification: `$ actionlint .github/workflows/pages.yml`
- [x] 2.2 Describe the front page in the README, and correct the text about the public addresses.
  - Verification: `$ grep -n '## Front Page' README.md`

## Workflow follow-up

- dan-petty/github-workflows#319 adds the question for the folder to the template.
- The live list of recent work and the custom domain are separate items.
- Pending a person: the DNS records of danielpetty.com need the login at the DNS provider.

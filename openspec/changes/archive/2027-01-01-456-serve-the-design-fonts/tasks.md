# Tasks

## 1. The pages load the faces from their own origin

Kind: behavior.

- [x] 1.1 Change `test_design_base.py`, `test_front_page.py`, `test_pages_browser.py`,
  `test_stream_timeline_browser.py` and `test_security_headers.py` of
  `services/event-stream/tests`: `fonts.css` is the first file of the design base, each address in it
  is a file of the same copy, no page links a style sheet of another origin, the policy names no
  outside origin, and no fixture answers a request to Google Fonts. The tests fail while the pages
  load the faces from Google Fonts.
  - Verification: `$ uv run --directory services/event-stream pytest -q tests/test_design_base.py tests/test_security_headers.py`
- [x] 1.2 Write the export to the three folders, and replace the font links of `index.html` of the
  gallery and of `index.html` and `note.html` of the event stream with `fonts.css`.
  - Verification: `$ devops design export --check --out site/assets/design && devops design export --check --out k8s/pixelfed/gallery/site && devops design export --check --out services/event-stream/src/static/design`
- [x] 1.3 Take `style-src` and `font-src` out of the policy in `services/event-stream/src/security.py`.
  - Verification: `$ make test && make lint`

## 2. The gallery serves the font files

Kind: manifests.

- [x] 2.1 Add `site/fonts.css` to `pixelfed-gallery-site`, add the generator `pixelfed-gallery-fonts`
  with the files of `site/fonts/`, and mount it at `/var/www/public/gallery/fonts`.
  - Verification: `$ make k8s-policy`

## 3. Documents

Kind: documents.

- [x] 3.1 Describe the files of the base, the command that updates them, the policy and the second
  ConfigMap in `README.md` and `ARCHITECTURE.md`.
  - Verification: `$ ! git grep -n -i -e 'google fonts' -e fonts.googleapis.com -e fonts.gstatic.com -- README.md ARCHITECTURE.md site k8s services`

## Workflow follow-up

- Pending a person: the merge of the pull request, because only a person merges a pull request
  outside homelab.
- Pending an agent after the release: open `/gallery/`, the timeline and one note in a browser, not
  later than 14 days after the deployment. Each face loads with the status 200 from the host of the
  page, and no request goes to an origin of Google Fonts.

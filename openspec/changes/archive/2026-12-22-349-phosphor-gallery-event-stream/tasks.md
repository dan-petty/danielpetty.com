# Tasks

## 1. Give both page sets the design base and its components

Kind: behavior. Reads: `k8s/pixelfed/gallery/site/`, `services/event-stream/src/static/`, `services/event-stream/src/templates/`, `docs/DESIGN.md` of dan-petty/devops-cli. Changes: `k8s/pixelfed/gallery/site/`, `k8s/pixelfed/gallery/kustomization.yaml`, `services/event-stream/src/static/`, `services/event-stream/src/templates/`, `services/event-stream/tests/test_design_base.py`, `services/event-stream/pyproject.toml`, `services/event-stream/uv.lock`.

- [x] 1.1 Write `services/event-stream/tests/test_design_base.py` first. It parses `gallery.css` and `style.css` with tinycss2 and refuses a literal color, font, length and time, a variable that the base does not declare, a variable of the style sheet and a selector with a `phosphor-` class. It reads the three pages and the two scripts for the links of the base and for the classes of the components. It compares the two copies of the base. Add tinycss2 to the `dev` extra.
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest tests/test_design_base.py` fails on the base
- [x] 1.2 Write the five files of the design base into `k8s/pixelfed/gallery/site/` and into `services/event-stream/src/static/design/` with `devops design export`, and list the five files of the gallery in the ConfigMap `pixelfed-gallery-site` of `k8s/pixelfed/gallery/kustomization.yaml`. Link the files in the three pages, give the components their `phosphor-` classes in the pages and in `gallery.js` and `app.js`, and write `gallery.css` and `style.css` again with only the rules that the base does not give.
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest tests/test_design_base.py` passes
- [x] 1.3 Keep the logic of the gallery page and the manifests valid.
  - Verification: `$ make test-gallery-page && kustomize build k8s/pixelfed > /dev/null` passes

## 2. Allow only the origin of the app in the policy

Kind: behavior. Reads: `services/event-stream/src/security.py`, `services/event-stream/tests/test_security_headers.py`. Changes: `services/event-stream/src/security.py`, `services/event-stream/tests/test_security_headers.py`.

- [x] 2.1 Write the failing test `test_policy_allows_no_outside_origin` in `services/event-stream/tests/test_security_headers.py`: each source of each directive is `'self'` or `'none'`.
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest tests/test_security_headers.py` fails on the base
- [x] 2.2 Remove the two origins of Google Fonts from `CONTENT_SECURITY_POLICY` in `services/event-stream/src/security.py`: the pages load no file from them.
  - Verification: `$ uv run --directory services/event-stream --locked --extra dev pytest && uv run --directory services/event-stream --locked --extra dev ruff check .` passes

## 3. Check the pages in a browser

Kind: other. Reads: the three pages. Changes: none.

- [x] 3.1 Serve the gallery page, the timeline page and the page of a note with fixture data. Open each page in Chromium at 320 px, 400 px and 1280 px with the light and the dark color setting. Read the scroll width of the document, the contrast of each text color on its ground and on a band of a screen panel, and the outline of each element that gets the focus from the key Tab.
  - Verification: the scroll width is not more than the width of the window, each contrast is 4.5:1 or more, and each element with the focus has an outline of 2 px

## 4. Record the look in the documents

Kind: other. Reads: `README.md`, `ARCHITECTURE.md`, `services/event-stream/README.md`. Changes: `README.md`, `ARCHITECTURE.md`, `services/event-stream/README.md`.

- [x] 4.1 In `README.md`, add the section "Design Base of the Pages" with the two copies, the command that writes them and the rules of a page style sheet, and change the entry Look of the section Gallery and the entry Interactive Timeline. In `ARCHITECTURE.md`, state that the ConfigMap of the gallery holds the base and that the policy allows the origin of the app only. In `services/event-stream/README.md`, state where the look comes from.
  - Verification: `$ grep -c "Design Base of the Pages" README.md ARCHITECTURE.md services/event-stream/README.md` gives 1 or more for each file

## Workflow follow-up

- Pending a person: the merge of the pull request.

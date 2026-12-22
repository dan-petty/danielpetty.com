# Proposal

## Why

The gallery page (`k8s/pixelfed/gallery/site/`) and the two pages of the event stream (`services/event-stream/src/`) have styles of their own: the colors of the desert southwest on the gallery, and a dark page with the face Inter on the event stream. They do not read the design variables. The owner direction of 2026-12-21 gives the concept "phosphor session" to each page. The design base of dan-petty/devops-cli gives the variables and the components of that concept. #349

## What Changes

- Each page set holds a copy of the five CSS files of the design base: `k8s/pixelfed/gallery/site/` for the gallery, and `services/event-stream/src/static/design/` for the event stream. The command `devops design export` of dan-petty/devops-cli writes them. The copies come from commit `b29df26ee1ce` of dan-petty/devops-cli.
- `k8s/pixelfed/gallery/kustomization.yaml` puts the five files into the ConfigMap `pixelfed-gallery-site`.
- The three pages load the five files in their order before their own style sheet, and they mark the menu bar, the hero, the section rule, the screen panel, the cards and the buttons with the `phosphor-` classes of the base. `gallery.js` and `app.js` give the base classes to the parts that they build. No script changes what it does.
- `gallery.css` and `style.css` keep only the rules that the base does not give. They read each color, font, length and time from a variable of the base, and they declare no variable.
- The viewer of the gallery shows a photo on the screen color of the dark form of the base, also on a page in the light form. The black ground of the viewer goes, because the base has no black.
- The pages of the event stream load the faces Source Sans 3 and Source Code Pro from Google Fonts, with the font links of the gallery page. The Content-Security-Policy of the event stream allows the origin of the app and the two origins of Google Fonts only.
- The timeline page keeps each link. The links to the JSON feed and to NodeInfo are 88x31 buttons in the footer.
- `services/event-stream/tests/test_design_base.py` checks the two style sheets, the links and the classes of the three pages and of the two scripts. It reads the CSS with tinycss2, a new test dependency of the event stream.
- `README.md`, `ARCHITECTURE.md` and `services/event-stream/README.md` describe the look and the source of the base.
- The change fits one pull request.

## Capabilities

### New Capabilities

- `event-stream-page`: the look of the timeline page and of the note page

### Modified Capabilities

- `gallery-page`: the requirement on the colors of the desert southwest goes, and four requirements on the design base come

## Impact

- Visitors: the three pages have a new look in a light and a dark form. The event stream had only a dark form.
- Code: `k8s/pixelfed/gallery/site/`, `k8s/pixelfed/gallery/kustomization.yaml`, `services/event-stream/src/static/`, `services/event-stream/src/templates/`, `services/event-stream/src/security.py`, `services/event-stream/tests/`
- Dependencies: tinycss2 in the `dev` extra of the event stream
- Documents: `README.md`, `ARCHITECTURE.md`, `services/event-stream/README.md`
- Deleted: the palette of the desert southwest in `gallery.css`, and the variables, the gradients and the font link for the face Inter of the event stream pages

## Feasibility

- dan-petty/devops-cli#10917 is closed. `devops design export --out <dir>` of commit `b29df26ee1ce` wrote the five files into each of the two folders.
- Gallery: `k8s/pixelfed/gallery/kustomization.yaml` makes the ConfigMap from a list of files, and `web-patch.yaml` mounts it at `/var/www/public/gallery`. A key of a ConfigMap holds no `/`, so the five files are beside `index.html`. `kustomize build k8s/pixelfed` gives a ConfigMap of 68 kB, and the limit is 1 MiB.
- Event stream: `src/main.py` serves `src/static` at `/static`, and the `Dockerfile` copies `src/` into the image. The policy `default-src 'self'` permits the files.
- A returning visitor of the gallery gets the new files at the next load: `k8s/pixelfed/gallery/ingress.yaml` sets `Cache-Control: private, no-cache` on the route `/gallery`.
- The route `/static` of the event stream sets no cache header. `k8s/pixelfed/gallery/ingress.yaml` records that Cloudflare then keeps a style sheet for 2 hours and tells the browser to keep it for 8 hours. For that time, a returning visitor can get the new page with the old `style.css` and `app.js`. This change does not add a cache rule.
- The repository has no browser test, and its CI installs no browser. The proof of the contrast and of the page width is a check in a browser, as for the existing requirement of `gallery-page`.

## Existing Tool Considered

The design base of dan-petty/devops-cli covers the need: `devops design export` writes the variables and the components, and `--check` finds an old copy. tinycss2 parses the CSS in the test. The change adds no CSS framework and no build step. The alternatives check of 2026-12-21 in #349 found no other open tool.

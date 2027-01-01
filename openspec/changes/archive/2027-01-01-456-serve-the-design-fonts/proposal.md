# Proposal: serve the design fonts from the own origin

## Why

The gallery and the two pages of the event stream load their faces from Google Fonts (#456). So the
browser of each visitor sends a request to two outside origins, and the Content-Security-Policy of
the event stream names them. The front page serves the same faces from its own origin.
`devops design export --check` also exits with code 1 for these two copies of the design base,
because `fonts.css` and the folder `fonts/` are absent there.

## What Changes

- The copies of the design base in `k8s/pixelfed/gallery/site/` and in
  `services/event-stream/src/static/design/` hold `fonts.css` and `fonts/`, as the export of
  devops-cli writes them.
- The gallery page, the timeline page and the note page load `fonts.css` from their own origin and
  name no origin of Google Fonts.
- The Content-Security-Policy of the event stream names no outside origin.
- The ConfigMap `pixelfed-gallery-fonts` holds the font files of the gallery. The web container of
  Pixelfed mounts it at `fonts/` in the folder of the page.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `event-stream-page`: the pages load the faces from their own origin, and the policy names no
  outside origin.
- `gallery-page`: the page loads the faces from its own folder.

## Impact

- `k8s/pixelfed/gallery/`: `kustomization.yaml`, `web-patch.yaml`, `site/index.html`, and the files
  of the export.
- `services/event-stream/src/`: `security.py`, the two templates, and the files of the export.
- `site/assets/design/`: `phosphor.css` and `tokens-light.css` of the same export, so the three
  copies are of one version. They change only the height and the start of the paper bands in the light
  theme.
- Tests of the design base, of the policy and of the pages in a browser.
- `README.md` and `ARCHITECTURE.md`.
- Each of the two copies gets about 122 kB more. A page loads only the faces that it uses: 4
  files with 55 kB in total.
- The font files hold the letters of the Western European languages. Google Fonts also gave other
  subsets, so a letter such as `ł`, or of a different script, shows in a system face.
- The change fits one pull request.

## Feasibility

- `devops design export --check --out <folder>` of devops-cli 0.461.21 exits with code 0 for each of
  the three folders after the export.
- `phosphor.css`, `gallery.css` and `style.css` use only `--font-family-sans` and
  `--font-family-mono`, which are the two faces that the pages loaded before. So no text of the
  pages gets a different face.
- The kubelet makes the folder of a mount that is inside a ConfigMap mount
  (`MakeNestedMountpoints` in `pkg/volume/util` of Kubernetes). The CoreDNS deployment of k3s uses
  this form: it mounts a ConfigMap at `/etc/coredns/custom` inside the ConfigMap at `/etc/coredns`.
- `kustomize build k8s` puts the 7 font files in `binaryData`. The ConfigMap has 174 kB as YAML,
  below the limit of 1 MiB for an object and of 256 KiB for the annotation of a client-side apply.

**Premise verdict:** holds

## Existing Tool Considered

`devops design export` of devops-cli writes the files and compares them. They come from Fontsource
(OFL-1.1), which the alternatives check of #456 names. `configMapGenerator` of Kustomize takes
binary files. The change writes no code of its own.

The change deletes the font links of three pages, the two font origins of the policy, the step of
the README that removes the font files after an export, and the fixture answers for Google Fonts in
the browser tests.

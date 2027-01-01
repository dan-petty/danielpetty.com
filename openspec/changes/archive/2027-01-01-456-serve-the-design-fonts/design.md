# Design: serve the design fonts from the own origin

## Context

Apache of the Pixelfed web container serves the gallery from a ConfigMap mount. `fonts.css` names
its files as `./fonts/<file>`, and a key of a ConfigMap cannot hold a `/`.

## Decisions

### Decision: a ConfigMap of the font files, with a mount at `fonts/`

A second `configMapGenerator` entry holds the font files and their license, and the container mounts
it inside the folder of the page. Each file keeps the name that the export gives.

Rejected:

- A projected volume, or `items` with a `path` for each file: it gives the same folder, and it needs
  one more list of the file names that a person must keep equal to the export.
- A change of the addresses in `fonts.css`: the file then differs from the export, and
  `devops design export --check` fails.
- The npm package of Fontsource: it has the same files, and it adds a Node step and gives no check
  against the design base.

### Decision: the policy has no directive for styles and fonts

`default-src 'self'` covers both. A directive that repeats the default adds nothing.

Rejected:

- `style-src 'self'; font-src 'self'`: the browser applies the same rule with and without them.

### Decision: no check of the copies in CI

`make test` compares the CSS files of the two copies and looks for each font file that `fonts.css`
names.
`devops design export --check` needs a pinned devops-cli image, which changes with each release of
devops-cli, and a copy that is some releases old is no fault of a page.

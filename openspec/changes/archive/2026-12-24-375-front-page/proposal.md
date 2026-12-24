# Publish a front page on GitHub Pages

## Why

GitHub Pages shows a generated copy of the README for this repository (#375). A hiring manager or a client who opens the address gets the runbook of a server. No page says who the owner is, that he is available for hire, or how to write to him.

## What Changes

- The folder `site/` holds a static front page, a 404 page and the files for link previews and search engines.
- The Pages workflow publishes `site/` with the input `site-path`, and it starts when a file of `site/` changes. The generated README site goes away, because a repository has one Pages site.
- The README describes the front page, and it says which addresses of the server are not public.
- The page has no live data. The change fits one pull request.

## Capabilities

### New Capabilities

- `front-page`: what the front page tells a visitor, and what it loads.

## Impact

`site/`, `.github/workflows/pages.yml`, `README.md`, `ARCHITECTURE.md` and one test file of the event stream. The image and the manifests do not change.

## Feasibility

- `pages.yml` of dan-petty/github-workflows at the pinned commit of v0.24.0 has the input `site-path`. It checks that the folder holds an `index.html` and publishes it.
- `devops design export` of devops-cli 0.422.5 writes the token files, `phosphor.css`, `fonts.css` and the font files.
- On 2026-12-24, public DNS gives no A or AAAA record for danielpetty.com, so the project address of GitHub Pages is the first address of the page.

## Existing Tool Considered

The reusable Pages workflow publishes the folder, and the design base of devops-cli gives the style. A site generator was not necessary for one page. The change deletes no internal code.

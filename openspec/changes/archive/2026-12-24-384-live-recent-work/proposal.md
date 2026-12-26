# Proposal: #384

## Why
The section "Recent open source work" of the front page holds one static sentence (#384). A visitor sees no recent work, although the event stream gives a public feed of merged pull requests and releases.

## What Changes
- `site/assets/live.js` reads the public feed one time for each page load and fills a table: repository, latest merged pull request or release, date.
- The static sentence stays in the HTML. The script replaces it only when the feed gives one valid row or more. If not, an Info mark says that the live list is not available.
- One sentence says that GitHub Pages serves the page and that the list comes from a Kubernetes cluster in a homelab.
- The Content-Security-Policy of `index.html` permits a connection to `https://api.danielpetty.com`.
- `make test-front-page` runs the script in Node, and the CI job of the gallery page runs it too.

## Capabilities
- `front-page`: new requirements for the request, the table, a bad feed and a feed that does not answer. The requirement about the files of the site changes for the script and the feed.

## Impact
`site/`, `README.md`, `Makefile`, `.github/workflows/ci.yml` and two test files. The image and the manifests do not change. The change fits one pull request.

## Feasibility
- On 2026-12-24 the feed of the running service gave 18 items, newest first, with `Access-Control-Allow-Origin: *` and `Cache-Control: public, max-age=300`.
- `services/event-stream/src/harvester.py` gives each item the repository and its type as tags. `src/main.py` gives the date with no time of day.
- Chromium of Playwright 1.65.1 showed the page with good data, HTTP 503, no answer, invalid JSON, an empty list and an unknown host. It reported no violation of the policy and no sideways scroll at 320, 360 and 1280 px, in light and dark.

## Existing Tool Considered
A feed widget needs an outside origin, and a template library is a dependency for one table. `fetch`, `URL` and `AbortSignal.timeout` of the browser cover the need in less than 100 lines. The table and the mark are components of the design base. The estimated cost to build it is 60,000 tokens and 2 hours. The change deletes no internal code.

# Proposal: #103

## Why
A browser still kept the style sheet and the scripts of `/gallery/` for 8 hours (#103). The route `/gallery` set `Cache-Control: no-cache`, and Cloudflare replaced that header with `max-age=28800` on each `.css` and `.js` reply. Cloudflare asked the origin at each request, so its own copy was new, but the browser did not ask.

## What Changes
- The Middleware `gallery-no-cache` in `k8s/pixelfed/gallery/ingress.yaml` sets `Cache-Control: private, no-cache`.
- `README.md` and `ARCHITECTURE.md` name the new value and the reason for the word `private`.

## Capabilities
- Modified: `gallery-page`, the requirement "A change of the page shows at the next load" names the header that reaches the browser.

## Impact
- A browser asks the origin for each file of the page at each load, and Apache answers 304 for a file that did not change.
- Cloudflare keeps no copy of the files of the page and sends each request to the origin. It did the same with `no-cache`, where it asked the origin at each request.
- The tiles and the media keep their cache behavior.

## Feasibility
- The fault, measured on the host: Traefik sent `Cache-Control: no-cache` for `/gallery/gallery.css` (read with a port-forward to Traefik). Through Cloudflare, the reply had `cache-control: max-age=28800` and `cf-cache-status: EXPIRED` at each request.
- The fix, measured on the host with a temporary route to the same file, two requests for each value. `private, no-cache` passed with no change and `cf-cache-status: BYPASS`. `no-store` and `private, max-age=0, must-revalidate` passed in the same way.
- The change fits one pull request.

## Existing Tool Considered
- The `headers` middleware of Traefik covers the need, and the stack has it. The change builds nothing and deletes no internal code.

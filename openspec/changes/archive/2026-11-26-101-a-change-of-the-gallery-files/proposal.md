# Proposal: #101

## Why
After a change of the gallery files, a visitor got the old style sheet and the old scripts of `/gallery/` for hours (#101). The files have fixed names, and the origin sent no `Cache-Control` for them. Cloudflare then kept a `.css` or `.js` file for 2 hours and told the browser to keep it for 8 hours. The page file itself was new, so a load could mix files of two versions: the new `gallery.js` does not start with the old `lib.js`.

## What Changes
- `k8s/pixelfed/gallery/ingress.yaml` gets the Ingress `pixelfed-gallery` for the path `/gallery` and the Traefik Middleware `gallery-no-cache`, which sets `Cache-Control: no-cache` on each reply of that path.
- `ARCHITECTURE.md` and `README.md` name the route and its reason.

## Capabilities
- Modified: `gallery-page` gets the requirement that a change of the page shows at the next load.

## Impact
- A browser asks the origin for each file of the page at each load. Apache answers 304 for a file that did not change, and the four files have 30 KiB together.
- Cloudflare keeps no copy of the files of the page. The tiles below `/storage/tiles` and the media below `/storage` keep their cache behavior.
- A browser that has the old files keeps them until its copy ends (8 hours at most) or until a reload with no cache.

## Feasibility
- The fault, measured on the host 20 minutes after the rollout of the theme: the pod served the new `gallery.css`, and the same path through Cloudflare gave the old file with `cf-cache-status: HIT`, `age: 5601` and `cache-control: max-age=28800`.
- Cloudflare does not keep a reply with `no-cache`. Its document "Default cache behavior" says that Cloudflare does not cache the resource when `Cache-Control` is `private`, `no-store`, `no-cache` or `max-age=0`. Measured on the host: a path that ends in `.css` and gets `cache-control: no-cache, private` from Pixelfed has `cf-cache-status: BYPASS`, and the header passes with no change.
- Apache answers a conditional request for a gallery file with 304 (measured in the web container with `If-Modified-Since`).
- The rule of each Ingress in the namespace gets the real host from the ConfigMap `pixelfed-host` (`k8s/kustomization.yaml`), so the new Ingress needs no other change.
- The change fits one pull request.

## Existing Tool Considered
- The `headers` middleware of Traefik covers the need. The stack uses it for `security-headers` and `media-cache`. The change builds nothing and deletes no internal code.

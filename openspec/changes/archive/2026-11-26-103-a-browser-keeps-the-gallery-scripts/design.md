# Design

## Decisions
- The value is `private, no-cache`. `private` keeps the file out of the cache of Cloudflare, and Cloudflare then does not change the header. `no-cache` lets the browser keep its copy and makes it ask the origin before each use.

## Rejected alternatives
- `no-store`: rejected. It passes Cloudflare with no change, but a browser then loads the 30 KiB of the page again at each load, with no 304.
- `private, max-age=0, must-revalidate`: rejected. It passes Cloudflare in the same way and has the same effect as `private, no-cache` with more words.
- The setting "Browser Cache TTL: Respect Existing Headers" of the Cloudflare zone: rejected. It is a setting outside this repository, and it changes each host of the zone.

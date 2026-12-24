# Proposal: make feed.json ready for public readers

## Why

The front page will read `/feed.json` of the event stream across origins, so each person on the internet can read it (#376). The feed was made for the private site. It shows the private host in two fields, and it gives the 50 newest rows of each source with no filter. It also sends no cache header and no CORS header.

## What Changes

- The harvester adds a type tag to each GitHub item: `push`, `pr-opened`, `pr-merged` or `release`. An update of a stored item also updates its tags.
- `/feed.json` becomes an allow list: merged pull requests and releases of the source `github`, at most 14 days old, at most 50 items. The query applies the filter before the limit.
- An item shows its id, address, title, tags and date. The date has no time of day. `content_text` repeats the title, so the feed holds no release text.
- The optional settings `SITE_URL` and `FEED_URL` give `home_page_url` and `feed_url`. Without a value, each address comes from `APP_DOMAIN`. The ConfigMap sets both.
- The route sends `Cache-Control: public, max-age=300` and `Access-Control-Allow-Origin: *`. No other route sends these two values.
- The timeline page, `/api/activities`, the event stream and the outbox keep each item.
- The change opens no route. It fits one pull request.

## Capabilities

### New Capabilities

- `public-feed`: what an anonymous reader gets from `/feed.json`.

### Modified Capabilities

None.

## Impact

- Code: `db.py`, `harvester.py`, `main.py` and `settings.py` in `services/event-stream/src`
- Manifests: `k8s/event-stream/kustomization.yaml`
- Documents: `services/event-stream/README.md`
- Dependencies: none
- A reader of the present feed on the private site gets fewer items. The link to the feed on the timeline page still works, and `/api/activities` gives the full list.
- The timeline page shows the type tag as one more tag of each GitHub item.
- Deleted: three copies of the code that turns a row into an item. One function in `db.py` replaces them.

## Feasibility

**Premise verdict:** holds

- `json_feed` in `src/main.py` built `home_page_url` and `feed_url` from `APP_DOMAIN` and returned `get_recent(limit=50)` with `content_text`.
- `_parse_github_event` in `src/harvester.py` gave each item the tags `github`, `code` and the repository, with no type.
- `src/static/app.js` reads `/api/activities` and `/api/stream/events`. No code of the repository reads `/feed.json`; the timeline page only links it.
- The newest 100 events of `GET /users/dan-petty/events/public` held 18 `PullRequestEvent` with the action `merged` in less than 2 hours. The address gives public events only.
- JSON Feed 1.1 (https://www.jsonfeed.org/version/1.1/) says of `content_html` and `content_text`: "one or both must be present". It asks for an RFC 3339 date, so a date needs a time.

## Existing Tool Considered

`CORSMiddleware` of Starlette is installed. It covers the whole app, and this change needs the header on one route, so the route sets two fixed headers with `JSONResponse`. SQLite has `json_each`, so the filter needs no new column and no migration. The rest is a filter on the own data of the service, for which no library exists. The cost is about 15,000 tokens to build, and one short query and one constant block to keep.

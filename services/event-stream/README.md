# Event Stream Service (`danielpetty.com`)

Lightweight, asynchronous event aggregator and ActivityPub actor for [danielpetty.com](https://danielpetty.com).

## Features
- **Activity Harvester**: Ingests public GitHub activity (`dan-petty`): pushes (`PushEvent`), opened and merged pull requests (`PullRequestEvent`) and releases (`ReleaseEvent`). One harvest reads up to 100 GitHub events in one request (`per_page=100`). It also ingests RSS/Atom articles. The last tag of each GitHub item is its type: `push`, `pr-opened`, `pr-merged` or `release`.
- **ActivityPub Actor**: Implements W3C ActivityPub / ActivityStreams 2.0 actor (`/users/dan`), WebFinger (`/.well-known/webfinger`), and OrderedCollection outbox (`/users/dan/outbox`).
- **Real-Time Stream**: Live Server-Sent Events (SSE) feed (`/api/stream/events`) and JSON Feed v1.1 of the recent public work (`/feed.json`).
- **Timeline Web Interface**: Responsive timeline UI for public visitors, in a light and a dark form. Jinja2 templates in `src/templates` render the timeline page and the note pages, with autoescape on. The look comes from the design base in `src/static/design` (README.md of the repository, "Design Base of the Pages"). `src/static/style.css` holds only the rules that the base does not give.
- **State of the Timeline**: A mark beside the heading shows the state of the connection to `/api/stream/events`: "Connecting", "Live", or "Not live". "Not live" gives the time in UTC of the last answer that the page got. When the server refuses the stream, such as during a deployment, the page asks for it again after 10 s. When the first request of `/api/activities` fails, the page tells the fault and the next step. A connection can be dead but not closed. Then no ping of the server comes, and the mark changes to "Not live" after 45 s, which is three ping intervals.
- **Report a Mistake**: The footer of the timeline and of a note has a link that opens an issue of this repository with the name and the path of the page. It does not give the host, because the host is private and an issue is public.
- **Persistence**: Async SQLite storage (`aiosqlite`) with idempotent deduplication.

## Static files

The service mounts `src/static` at `/static`. Each response for a file under `/static/` with status `200`, `206` or `304` carries `Cache-Control: public, max-age=31536000, immutable`. Error responses (`4xx`/`5xx`) and paths outside `/static/` carry no such header. The middleware `StaticCacheControlMiddleware` in `src/static_assets.py` sets it.

The service computes the version of the static files from the relative path and content of each file under `src/static` with SHA-256, and gives the first 12 hexadecimal characters to the templates as `static_version`. Each `/static` link of the timeline page and the note page has the query `?v={{ static_version }}`, so a deploy that changes a static file changes each link address with no hand-set number.

## Public feed

`/feed.json` is made for anonymous readers. It is the only path with a public route ([k8s/event-stream/route.yaml](../../k8s/event-stream/route.yaml)). The timeline page does not use it: the page reads `/api/activities` and `/api/stream/events`, which keep each item.

| Rule | Value |
| --- | --- |
| Items | Merged pull requests and releases from the public GitHub events. An item of another type or of another source is never in the feed. |
| Title | A merged pull request has its real title. The public events hold no title, so each harvest that finds a merge sends one GitHub search for the 100 latest merged public pull requests of the user. When the search fails or does not hold the pull request, a stored title stays, and a new item gets `Merged pull request #<number> in <owner/name>`. A failed search adds 1 to `event_stream_harvest_failures_total`. |
| Age and number | At most 14 days old, and at most the 50 newest items. |
| Fields of an item | `id`, `url`, `title`, `content_text`, `date_published` and `tags`. |
| Text | `content_text` repeats the title, because JSON Feed 1.1 requires a content field. The text of a release is not in the feed. |
| Date | `date_published` has the UTC date with the time `00:00:00Z`. |
| Tags | The tags hold the repository (`owner/name`) and the type (`pr-merged` or `release`). |
| Addresses | `SITE_URL` gives `home_page_url`, and `FEED_URL` gives `feed_url`. |
| Headers | `Cache-Control: public, max-age=300` and `Access-Control-Allow-Origin: *`. No other route sends these two values. |

### Remove a repository that becomes private

The harvester reads only public events, but it keeps the rows that it has. When a repository becomes private, its items stay in the feed for at most 14 days. They stay longer in the timeline. To remove them at once, run this command. Replace `owner/name` with the name of the repository, in the letter case that GitHub shows:

```bash
kubectl -n danielpetty-com exec -i deployment/event-stream -- python - owner/name <<'EOF'
import os
import sqlite3
import sys

with sqlite3.connect(os.environ["EVENT_DB_PATH"]) as db:
    rows = db.execute(
        "DELETE FROM activities WHERE source = 'github' "
        "AND EXISTS (SELECT 1 FROM json_each(tags_json) WHERE value = ?)",
        sys.argv[1:],
    )
    print(rows.rowcount, "rows deleted")
EOF
```

A browser or a cache can keep the old feed for 5 more minutes.

## Probes

| Path | Probe | What it checks |
|---|---|---|
| `/healthz` | Liveness | Only that the process answers. It does no I/O, so a slow or locked store does not cause a restart. It always returns `200`. |
| `/readyz` | Readiness | That the SQLite store answers one short query in 1 s. It returns `200` when the query succeeds. It returns `503` when the store cannot be opened or does not answer in time. |

On SIGTERM, uvicorn closes its listen socket before it waits for open requests. Thus a probe gets no connection while the process stops.

## Shutdown

The image starts uvicorn with `--timeout-graceful-shutdown 20` and `--no-access-log`.

1. On SIGTERM, each open event stream ends with its last chunk in less than 1 s. The browser then connects again and sends `Last-Event-ID` (see [ARCHITECTURE.md](../../ARCHITECTURE.md), section 3).
2. After 20 s, uvicorn cancels each request that is still open.
3. The lifespan shutdown stops the harvester and logs `Background harvester terminated cleanly.`

The pod grace period is 30 s, so the process stops before SIGKILL. The access log is off, because each access line holds the client address.

## Backup

`python -m src.backup` writes a consistent copy of the store at `EVENT_DB_PATH` to stdout. It uses the online backup API of SQLite, so the service can write during the copy. It keeps the copy in a temporary directory under `TMPDIR` and deletes it before it exits. On an error, it writes nothing to stdout and exits with a code other than 0. K8up runs the command each day in the container ([README.md](../../README.md), "Backup and Restore").

## Settings

The service reads its settings from environment variables when it starts (`pydantic-settings`, `src/settings.py`). The service does not start when a required setting is missing or when a value is not valid. The error names the setting and does not show the values. An empty variable counts as unset, so the default applies.

| Setting | Type | Default | Required | Use |
| --- | --- | --- | --- | --- |
| `APP_DOMAIN` | host name | none | yes | Host of the actor, WebFinger, outbox, NodeInfo, object and note URLs, and of the handle on the timeline page. |
| `ACTOR_NAME` | string | `dan` | no | Name of the ActivityPub actor. The handle is `@ACTOR_NAME@APP_DOMAIN`. |
| `DISPLAY_NAME` | string | `Daniel Petty` | no | Display name of the actor, and the name on the timeline page. |
| `SUMMARY` | string | `Personal public internet activity stream and federated notes` | no | Summary of the actor and description of the JSON Feed. |
| `GITHUB_USERNAME` | string | `dan-petty` | no | GitHub user whose public events the harvester reads, and the target of the GitHub link. |
| `GITHUB_TOKEN` | secret string | empty | no | GitHub token for a higher rate limit. |
| `NOTE_API_KEY` | secret string | empty | no | Bearer token for `POST /api/notes`. While it is empty, the service refuses note writes with `503`. |
| `BLOG_RSS_URLS` | comma-separated list of `https` URLs | empty | no | RSS or Atom feeds that the harvester reads. |
| `HARVEST_INTERVAL_SECONDS` | integer, 60 or more | `300` | no | Time between two harvest runs. |
| `EVENT_DB_PATH` | file path | `/data/events.db` | no | SQLite database file. |
| `PIXELFED_URL` | `http` or `https` URL | none | no | Target of the Pixelfed link on the timeline page. With no value, the page shows no Pixelfed link. |
| `SITE_URL` | `http` or `https` URL | `https://<APP_DOMAIN>/` | no | `home_page_url` of the JSON Feed. |
| `FEED_URL` | `http` or `https` URL | `https://<APP_DOMAIN>/feed.json` | no | `feed_url` of the JSON Feed. |
| `METRICS_PORT` | integer, 1 to 65535 | `9090` | no | Port of the Prometheus metrics listener. |

## Metrics

The service serves Prometheus metrics at `/metrics` on port `METRICS_PORT` (default `9090`). The `start_http_server` listener of `prometheus-client` serves them. The lifespan starts the listener and stops it. The app port `8000` has no `/metrics` route, because the proxy sends each path of port 8000 to the app. No proxy routes port 9090, and Compose maps it to no host port.

| Metric | Type | Labels | Meaning |
| --- | --- | --- | --- |
| `event_stream_harvest_last_success_timestamp_seconds` | gauge | `source` | Unix time of the last good harvest of the source. A harvest that gets no new items is a good harvest. The value is `0` until the first good harvest. |
| `event_stream_harvest_failures_total` | counter | `source` | Number of failures of the source. A harvest fails on a GitHub status other than `200`, a GitHub body that is not JSON, an HTTP or network error, or a feed status of 400 or more, and it does not change the timestamp. A failed search for the titles of pull requests also adds 1, but its harvest completes and sets the timestamp. |
| `event_stream_sse_clients` | gauge | none | Number of open streams on `/api/stream/events`. |

The label `source` is `github` for the GitHub events. For each feed in `BLOG_RSS_URLS`, it is the host of the feed URL, so two feeds on one host share their series. When the service starts, each configured source exports its two series with the value `0`. Thus a source that never succeeds has a series. The client also exports `event_stream_harvest_failures_created` and its own process and Python series.

## Development & Testing

`uv run` installs the packages of `uv.lock` into `.venv`, with the development tools of the group `dev` in `pyproject.toml`. Thus each command starts the locked version of its tool.

```bash
# Run tests. The browser tests skip when Chromium is not installed
uv run pytest

# Install Chromium and its system libraries for the browser tests
uv run playwright install --with-deps chromium

# Run linting
uv run ruff check .

# Start local server
APP_DOMAIN=localhost uv run uvicorn src.main:app --reload --port 8000

# Read the metrics of the local server
curl -s http://127.0.0.1:9090/metrics | grep '^event_stream_'
```

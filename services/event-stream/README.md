# Event Stream Service (`danielpetty.com`)

Lightweight, asynchronous event aggregator and ActivityPub actor for [danielpetty.com](https://danielpetty.com).

## Features
- **Activity Harvester**: Ingests public GitHub activity (`dan-petty`): pushes (`PushEvent`), opened and merged pull requests (`PullRequestEvent`) and releases (`ReleaseEvent`). It also ingests RSS/Atom articles.
- **ActivityPub Actor**: Implements W3C ActivityPub / ActivityStreams 2.0 actor (`/users/dan`), WebFinger (`/.well-known/webfinger`), and OrderedCollection outbox (`/users/dan/outbox`).
- **Real-Time Stream**: Live Server-Sent Events (SSE) feed (`/api/stream/events`) and JSON Feed v1.1 (`/feed.json`).
- **Timeline Web Interface**: Responsive, modern dark-mode timeline UI for public visitors. Jinja2 templates in `src/templates` render the timeline page and the note pages, with autoescape on.
- **Persistence**: Async SQLite storage (`aiosqlite`) with idempotent deduplication.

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

## Settings

The service reads its settings from environment variables when it starts (`pydantic-settings`, `src/settings.py`). The service does not start when a required setting is missing or when a value is not valid. The error names the setting and does not show the values. An empty variable counts as unset, so the default applies.

| Setting | Type | Default | Required | Use |
| --- | --- | --- | --- | --- |
| `APP_DOMAIN` | host name | none | yes | Host of the actor, WebFinger, outbox, NodeInfo, object, note and feed URLs, and of the handle on the timeline page. |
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

## Development & Testing

```bash
# Run tests
uv run pytest

# Run linting
uv run ruff check .

# Start local server
APP_DOMAIN=localhost uv run uvicorn src.main:app --reload --port 8000
```

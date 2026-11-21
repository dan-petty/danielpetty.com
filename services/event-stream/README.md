# Event Stream Service (`danielpetty.com`)

Lightweight, asynchronous event aggregator and ActivityPub actor for [danielpetty.com](https://danielpetty.com).

## Features
- **Activity Harvester**: Ingests public GitHub activity (`dan-petty`): pushes (`PushEvent`), opened and merged pull requests (`PullRequestEvent`) and releases (`ReleaseEvent`). It also ingests RSS/Atom articles.
- **ActivityPub Actor**: Implements W3C ActivityPub / ActivityStreams 2.0 actor (`/users/dan`), WebFinger (`/.well-known/webfinger`), and OrderedCollection outbox (`/users/dan/outbox`).
- **Real-Time Stream**: Live Server-Sent Events (SSE) feed (`/api/stream/events`) and JSON Feed v1.1 (`/feed.json`).
- **Timeline Web Interface**: Responsive, modern dark-mode timeline UI for public visitors.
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

## Development & Testing

```bash
# Run tests
uv run pytest

# Run linting
uv run ruff check .

# Start local server
uv run uvicorn src.main:app --reload --port 8000
```

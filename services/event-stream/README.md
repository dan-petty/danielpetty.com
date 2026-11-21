# Event Stream Service (`danielpetty.com`)

Lightweight, asynchronous event aggregator and ActivityPub actor for [danielpetty.com](https://danielpetty.com).

## Features
- **Activity Harvester**: Ingests public GitHub activity (`dan-petty`): pushes (`PushEvent`), opened and merged pull requests (`PullRequestEvent`) and releases (`ReleaseEvent`). It also ingests RSS/Atom articles.
- **ActivityPub Actor**: Implements W3C ActivityPub / ActivityStreams 2.0 actor (`/users/dan`), WebFinger (`/.well-known/webfinger`), and OrderedCollection outbox (`/users/dan/outbox`).
- **Real-Time Stream**: Live Server-Sent Events (SSE) feed (`/api/stream/events`) and JSON Feed v1.1 (`/feed.json`).
- **Timeline Web Interface**: Responsive, modern dark-mode timeline UI for public visitors.
- **Persistence**: Async SQLite storage (`aiosqlite`) with idempotent deduplication.

## Development & Testing

```bash
# Run tests
uv run pytest

# Run linting
uv run ruff check .

# Start local server
uv run uvicorn src.main:app --reload --port 8000
```

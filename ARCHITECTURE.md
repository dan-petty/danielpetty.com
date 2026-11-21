# Architecture Specification — danielpetty.com

This document describes the architectural layout, communication flows, protocols, and data models powering the containerized personal Fediverse server at `danielpetty.com`.

---

## 1. System Topology

```
                  ┌──────────────────────────────────────────────┐
                  │                 Public Internet              │
                  └───────┬───────────────────────────────┬──────┘
                          │ HTTPS :443                    │ HTTPS :443
                          │ danielpetty.com               │ pixelfed.danielpetty.com
                          ▼                               ▼
       ┌─────────────────────────────────────────────────────────────────┐
       │                   Caddy Edge Ingress Gateway                    │
       │  • Automatic TLS (Let's Encrypt / ZeroSSL)                      │
       │  • Security Headers (HSTS, X-Frame-Options)                     │
       │  • WebFinger Smart Multiplexing                                 │
       └───────────────┬─────────────────────────────────┬───────────────┘
                       │                                 │
        ┌──────────────▼──────────────┐   ┌──────────────▼──────────────┐
        │        event-stream         │   │         pixelfed-app        │
        │    (FastAPI / Python 3.13)  │   │      (PHP 8.4 / Apache)     │
        │                             │   │                             │
        │  • WebFinger & NodeInfo     │   │  • ActivityPub Media Engine │
        │  • ActivityPub Outbox       │   │  • Photo Sharing Web & API  │
        │  • Live SSE & Timeline UI   │   └──────────────┬──────────────┘
        └──────────────┬──────────────┘                  │
                       │                                 │
            ┌──────────▼──────────┐         ┌────────────┴────────────┐
            │  SQLite Event Store │         │                         │
            │   (/data/events.db) │         ▼                         ▼
            └─────────────────────┘   ┌───────────┐             ┌───────────┐
                                      │pixelfed-db│             │ pixelfed- │
                                      │(Postgres) │             │   redis   │
                                      └─────┬─────┘             └─────┬─────┘
                                            │                         │
                                            └────────────┬────────────┘
                                                         │
                                            ┌────────────┴────────────┐
                                            │                         │
                                            ▼                         ▼
                                    ┌───────────────┐         ┌───────────────┐
                                    │pixelfed-worker│         │   pixelfed-   │
                                    │   (Horizon)   │         │   scheduler   │
                                    └───────────────┘         └───────────────┘
```

---

## 2. Ingress & WebFinger Multiplexing

The Fediverse relies on RFC 7033 WebFinger discovery (`/.well-known/webfinger?resource=acct:...`) to locate actors across domains. Because `danielpetty.com` hosts both a personal event stream actor and a Pixelfed photo instance, Caddy provides declarative ingress routing:

### Routing Table

| Hostname | Path / Query | Target Backend | Purpose |
|---|---|---|---|
| `danielpetty.com` | `/.well-known/webfinger?resource=*pixelfed*` | `pixelfed-app:80` | Routes Pixelfed federated lookups |
| `danielpetty.com` | `/.well-known/webfinger` (default) | `event-stream:8000` | Routes `@dan@danielpetty.com` lookup |
| `danielpetty.com` | `/.well-known/nodeinfo*` | `event-stream:8000` | NodeInfo 2.0 federation metadata |
| `danielpetty.com` | `/users/dan*`, `/feed.*`, `/api/*`, `/` | `event-stream:8000` | Event stream and timeline UI |
| `pixelfed.danielpetty.com` | `/storage/*`, `/media/*` | `pixelfed-app:80` | Static media caching (30-day immutable) |
| `pixelfed.danielpetty.com` | `/*` | `pixelfed-app:80` | Pixelfed web app and federation API |

---

## 3. Personal Event Stream Protocol

### ActivityPub Actor
- **Actor URI**: `https://danielpetty.com/users/dan`
- **Type**: `Person`
- **Outbox URI**: `https://danielpetty.com/users/dan/outbox`
- **Activity Format**: W3C ActivityStreams 2.0 `Create` activities wrapping `Note` objects.
- **Audience**: Addressed to `https://www.w3.org/ns/activitystreams#Public`.
- **Read-Only Actor**: The actor has no `inbox`, `followers` or `following` link, no `publicKey` and no HTTP Signatures code. Thus a remote server cannot follow the actor or deliver to it. It can only read the outbox. To follow, people use the Pixelfed account `@dan@pixelfed.danielpetty.com`. Actor ids contain the domain, so federation waits for the final domain.
- **Resolvable URIs**: Each id and url that the service emits under its own domain returns `200`. An unknown id returns `404`.

| Path | Representation | Emitted as |
|---|---|---|
| `/activities/<id>` | `Create` activity (`application/activity+json`) | `id` of each outbox item |
| `/objects/<id>` | `Note` object (`application/activity+json`) | `id` of each `Note` |
| `/notes/<id>` | HTML page with a `rel="alternate"` link to `/objects/<id>` | `url` of a micro-note. GitHub and RSS items have an off-site `url`. |

### Normalized Event Ingestion Pipeline
The `ActivityHarvester` daemon polls external platforms at bounded intervals with exponential backoff and rate-limit awareness:

1. **GitHub Activity**:
   - Source: `https://api.github.com/users/dan-petty/events/public`
   - Events Tracked: `PushEvent` (branch, repository, link to the head commit; the API sends no commit messages), `PullRequestEvent` (actions `opened` and `merged` only: pull request number, repository, link to the pull request; the API sends no title), `ReleaseEvent` (version tags, release notes).
   - Rate Limits: Honors `x-ratelimit-remaining` and optional `GITHUB_TOKEN`.
2. **RSS / Atom Feeds**:
   - Content feeds fetched with `httpx` (10 s timeout) and parsed via `feedparser`.
   - Entry deduplication using SHA-256 fingerprint of the entry canonical link.
   - Entry date from `published`, else `updated`, stored as ISO 8601 UTC (`2021-09-14T10:00:00Z`), the GitHub `created_at` format. Entries with no date are skipped.
3. **Micro-Notes**:
   - Ingested via authenticated REST API endpoint (`POST /api/notes`).
   - Callers send `Authorization: Bearer <NOTE_API_KEY>`. While `NOTE_API_KEY` is empty, the endpoint refuses writes with `503`.

---

## 4. Persistence & Storage Architecture

### SQLite Storage (`/data/events.db`)
Normalized events are stored in SQLite using `aiosqlite` with WAL mode enabled:

```sql
CREATE TABLE activities (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_id TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    url TEXT NOT NULL,
    published_at TEXT NOT NULL,
    tags_json TEXT NOT NULL,
    media_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, source_id)
);
CREATE INDEX idx_activities_published ON activities (published_at DESC);
CREATE INDEX idx_activities_source ON activities (source);
```

### PostgreSQL 16 (`pixelfed-db`)
Houses relational data for Pixelfed, including users, posts, media records, follower relationships, and ActivityPub delivery logs.

### Redis 7 (`pixelfed-redis`)
Provides fast in-memory key-value caching, session state, and the queue backbone for Laravel Horizon workers handling image processing and ActivityPub federated broadcasts.

---

## 5. Security & Isolation Model

1. **Non-Root Containers**: Services run as dedicated unprivileged users (`appuser` with UID 1001 in `event-stream`).
2. **Network Isolation**: All internal container communications occur on the isolated Docker bridge network `fediverse-net`. Only Caddy binds to external host ports 80 and 443.
3. **Scoped Secrets**: The Pixelfed containers read only `pixelfed.env` (mounted at `/var/www/.env`, which holds the generated `APP_KEY`) and the database credentials. They do not get the stack `.env` file, so the Event Stream `GITHUB_TOKEN` stays out of Pixelfed.
4. **Bounded Input Truncation**: Harvester content buffers are capped at 500 characters to prevent database bloat and memory exhaustion.
5. **Automated Backups**: Backups retain 14 days of compressed PostgreSQL dumps and SQLite database snapshots.
6. **Content-Security-Policy**: The `event-stream` app sets the policy on each of its own responses (`src/security.py`). Thus the policy holds behind Caddy, behind Traefik on k3s, or with no proxy. Caddy does not set the policy, so Pixelfed does not get it. The policy allows scripts and styles from the same origin only, plus the Google Fonts stylesheet and font origins. It allows no inline script or style.
7. **Output Escaping**: The timeline puts activity text into the page with `textContent` only, and it makes a link only for an `http:` or `https:` URL. The ActivityPub Note escapes the title, content and URL before it puts them into its HTML `content`.

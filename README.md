# danielpetty.com — Personal Fediverse Server

[![CI](https://github.com/dan-petty/danielpetty.com/actions/workflows/ci.yml/badge.svg)](https://github.com/dan-petty/danielpetty.com/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Personal containerized Fediverse server for [danielpetty.com](https://danielpetty.com). It combines a real-time **Personal Event Stream** (aggregating public internet activity and exposing an ActivityPub actor) with a federated **Pixelfed** photo-sharing instance.

---

## Overview & Capabilities

1. **Personal Event Stream (`event-stream`)**:
   - **Activity Harvester**: Continuously tracks and indexes public internet activity, including GitHub commits, pull requests, and releases (`dan-petty`), blog/article RSS feeds, and micro-notes.
   - **ActivityPub Actor (`@dan@danielpetty.com`)**: Full W3C ActivityStreams 2.0 OrderedCollection outbox (`/users/dan/outbox`), actor discovery (`/users/dan`), and RFC 7033 WebFinger support. Each object (`/objects/<id>`), activity (`/activities/<id>`) and note page (`/notes/<id>`) that the outbox emits resolves. The actor is read-only: it has no inbox, so you cannot follow it. To follow, use the Pixelfed account `@dan@pixelfed.danielpetty.com`.
   - **Real-Time Stream**: Server-Sent Events (`/api/stream/events`) and JSON Feed v1.1 (`/feed.json`) syndication.
   - **Interactive Timeline**: Clean, modern, responsive dark-mode timeline displaying live events to web visitors.

2. **Pixelfed Image Server (`pixelfed-app`)**:
   - Federated photo-sharing platform running on `pixelfed.danielpetty.com`.
   - Complete background processing via Laravel Horizon (`pixelfed-worker`) and periodic task scheduling (`pixelfed-scheduler`).
   - Backed by PostgreSQL 16 and Redis 7 / Valkey.

3. **Caddy Edge Gateway (`caddy`)**:
   - Automated HTTPS via Let's Encrypt / ZeroSSL with HTTP/3 support.
   - Smart WebFinger multiplexing routing between the Event Stream and Pixelfed.
   - Hardened security headers (HSTS, CSP, X-Frame-Options, Referrer-Policy) and static asset caching.

---

## Architecture Diagram

```mermaid
graph TD
    Client["Internet / Fediverse"] -->|HTTPS :443| Caddy["Caddy Edge Ingress"]
    
    subgraph "danielpetty.com Container Stack"
        Caddy -->|"/.well-known/webfinger (dan) & /"| EventStream["Event Stream Service (FastAPI)"]
        Caddy -->|"pixelfed.danielpetty.com & /storage/*"| PixelfedApp["Pixelfed App (FPM/Nginx)"]
        
        subgraph "Personal Event Stream"
            EventStream --> Harvester["Activity Harvester (GitHub / RSS / Notes)"]
            EventStream --> EventDB[(Event Store / SQLite)]
        end
        
        subgraph "Pixelfed Stack"
            PixelfedApp --> PixelfedWorker["Pixelfed Worker (Horizon)"]
            PixelfedApp --> PixelfedCron["Pixelfed Scheduler"]
            PixelfedApp --> PixelfedDB[(PostgreSQL 16)]
            PixelfedApp --> PixelfedRedis[(Redis 7 / Valkey)]
            PixelfedWorker --> PixelfedDB
            PixelfedWorker --> PixelfedRedis
        end
    end
```

---

## Quickstart & Deployment

### 1. Prerequisites
- Docker Engine $\ge 24.0$ with Docker Compose v2.
- DNS A/AAAA records pointed to your server:
  - `danielpetty.com`
  - `pixelfed.danielpetty.com`

### 2. Configuration
Copy the example environment configuration and configure your secrets:

```bash
cp .env.example .env
```

Ensure you update:
- `DB_PASSWORD`: Set a secure PostgreSQL database password.
- `ADMIN_EMAIL`: Email for Let's Encrypt TLS certificate notifications.
- `GITHUB_TOKEN`: (Optional) GitHub Personal Access Token to avoid unauthenticated rate limits.

### 3. Initialize Pixelfed & Database
Run the automated bootstrap script to start the database, generate Laravel keys, run migrations, and optimize caches:

```bash
make setup-pixelfed
```

Once migrations finish, create your initial admin account:

```bash
docker compose exec pixelfed-app php artisan user:create
```

### 4. Start the Full Stack
Launch all services in the background:

```bash
make up
```

Verify service health:

```bash
make status
```

---

## Operational Runbook

| Action | Command |
|---|---|
| View live logs across all containers | `make logs` |
| View logs for a single service | `docker compose logs -f event-stream` |
| Restart all services | `make restart` |
| Run test suite on event stream | `make test` |
| Run code linter | `make lint` |
| Create database & state backup | `make backup` |
| Stop all containers | `make down` |

---

## Fediverse Discovery & Feeds

- **Follow**: Follow the Pixelfed account `@dan@pixelfed.danielpetty.com`. The `@dan@danielpetty.com` actor is read-only: you cannot follow it.
- **Photo Feed**: Visit `https://pixelfed.danielpetty.com` or follow `@dan@pixelfed.danielpetty.com`.
- **JSON Feed**: `https://danielpetty.com/feed.json`
- **NodeInfo 2.0**: `https://danielpetty.com/nodeinfo/2.0`
- **Live Event Stream**: `https://danielpetty.com/api/stream/events`

---

## License

This project is licensed under the [MIT License](LICENSE).

# Architecture Specification — danielpetty.com

This document describes the architectural layout, communication flows, protocols, and data models powering the containerized personal Fediverse server at `danielpetty.com`.

---

## 1. System Topology

### Hosted Cluster Topology

```
                  ┌──────────────────────────────────────────────┐
                  │          Cloudflare Edge Network             │
                  │   • Universal SSL / Cloudflare Access        │
                  │   • DDoS Protection & Wildcard Edge Route    │
                  └───────────────────────┬──────────────────────┘
                                          │ Cloudflare Tunnel (*.<domain>)
                                          ▼
                  ┌──────────────────────────────────────────────┐
                  │              k3s Cluster Node                │
                  │                                              │
                  │   ┌──────────────────────────────────────┐   │
                  │   │      Traefik Ingress Controller      │   │
                  │   │   • Host Routing (web entrypoint)    │   │
                  │   │   • Security Headers Middleware      │   │
                  │   │   • Rate & In-Flight Limiters        │   │
                  │   └───────────────────┬──────────────────┘   │
                  │                       │ TCP :8000            │
                  │   ┌───────────────────▼──────────────────┐   │
                  │   │    event-stream Deployment (1 Pod)   │   │
                  │   │   • FastAPI / Python 3.13            │   │
                  │   │   • In-Process Activity Harvester    │   │
                  │   │   • Prometheus Metrics (:9090)       │   │
                  │   └───────────────────┬──────────────────┘   │
                  │                       │ ReadWriteOnce        │
                  │   ┌───────────────────▼──────────────────┐   │
                  │   │  longhorn PersistentVolume, 2 copies │   │
                  │   │   • SQLite Storage (/data/events.db) │   │
                  │   └──────────────────────────────────────┘   │
                  └──────────────────────────────────────────────┘
```

### Local Development Topology

```
                  ┌──────────────────────────────────────────────┐
                  │                 Workstation                  │
                  └───────┬───────────────────────────────┬──────┘
                          │ HTTP :8000                    │ HTTP :8080
                          │ http://127.0.0.1:8000         │ http://127.0.0.1:8080
                          ▼                               ▼
         ┌─────────────────────────────┐   ┌─────────────────────────────┐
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

## 2. Ingress Routing

### Hosted Cluster Routing Table

The authoritative hosted deployment runs on the k3s cluster behind Cloudflare Zero Trust:

| Ingress Host | Path | Target Backend | Middlewares / Limits |
|---|---|---|---|
| `danielpetty-com.<domain>` | `/` | `event-stream:8000` | `security-headers` |
| `danielpetty-com.<domain>` | `/api/notes` | `event-stream:8000` | `security-headers`, `notes-rate-limit`, `notes-body-limit` |
| `danielpetty-com.<domain>` | `/api/stream/events` | `event-stream:8000` | `security-headers`, `stream-in-flight` |
| `pixelfed-danielpetty-com.<domain>` | `/storage`, `/media`, `/custom-emojis` | `pixelfed-web:80` | `security-headers`, `media-cache` |
| `pixelfed-danielpetty-com.<domain>` | `/storage/tiles` | `pixelfed-web:80` | `security-headers` |
| `pixelfed-danielpetty-com.<domain>` | `/gallery` | `pixelfed-web:80` | `security-headers`, `gallery-no-cache` |
| `pixelfed-danielpetty-com.<domain>` | `/` | `pixelfed-web:80` | `security-headers` |

Public traffic arrives through the Cloudflare edge tunnel (`*.<domain>`), enters Traefik via the `web` entrypoint,
and reaches internal ClusterIP services.

### Local Development Routing Table

Docker Compose exposes services directly on the loopback interface:

| Host / Port | Target Service | Purpose |
|---|---|---|
| `http://127.0.0.1:8000` | `event-stream:8000` | WebFinger, NodeInfo, feeds, API, and timeline UI |
| `http://127.0.0.1:8080` | `pixelfed-app:80` | Pixelfed web app, media, and API |

---

## 3. Personal Event Stream Protocol

### ActivityPub Actor
- **Actor URI**: `https://danielpetty.com/users/dan`
- **Type**: `Person`
- **Outbox URI**: `https://danielpetty.com/users/dan/outbox`
- **Activity Format**: W3C ActivityStreams 2.0 `Create` activities wrapping `Note` objects.
- **Audience**: Addressed to `https://www.w3.org/ns/activitystreams#Public`.
- **Read-Only Actor**: The actor has no `inbox`, `followers` or `following` link, no `publicKey` and no HTTP Signatures code. Thus a remote server cannot follow the actor or deliver to it. It can only read the outbox. To follow, people use the Pixelfed account `@dan@pixelfed.danielpetty.com`. Actor ids contain the domain. GitHub Pages serves the front page at `danielpetty.com`, so no server answers for these ids there, and federation needs a host of its own.
- **Resolvable URIs**: Each id and url that the service emits under its own domain returns `200`. An unknown id returns `404`.

| Path | Representation | Emitted as |
|---|---|---|
| `/activities/<id>` | `Create` activity (`application/activity+json`) | `id` of each outbox item |
| `/objects/<id>` | `Note` object (`application/activity+json`) | `id` of each `Note` |
| `/notes/<id>` | HTML page with a `rel="alternate"` link to `/objects/<id>` | `url` of a micro-note. GitHub and RSS items have an off-site `url`. |

### Normalized Event Ingestion Pipeline
The `ActivityHarvester` daemon polls external platforms at a fixed interval (`HARVEST_INTERVAL_SECONDS`, default 300, 60 or more):

1. **GitHub Activity**:
   - Source: `https://api.github.com/users/dan-petty/events/public`
   - Events Tracked: `PushEvent` (branch, repository, link to the head commit; the API sends no commit messages), `PullRequestEvent` (actions `opened` and `merged` only: pull request number, repository, link to the pull request; the API sends no title), `ReleaseEvent` (version tags, release notes).
   - Authentication: Sends the optional `GITHUB_TOKEN` when it is set.
2. **RSS / Atom Feeds**:
   - Content feeds fetched with `httpx2` (10 s timeout) and parsed via `feedparser`.
   - Entry deduplication using SHA-256 fingerprint of the entry canonical link.
   - Entry date from `published`, else `updated`, stored as ISO 8601 UTC (`2021-09-14T10:00:00Z`), the GitHub `created_at` format. Entries with no date are skipped.
3. **Micro-Notes**:
   - Ingested via authenticated REST API endpoint (`POST /api/notes`).
   - Callers send `Authorization: Bearer <NOTE_API_KEY>`. While `NOTE_API_KEY` is empty, the endpoint refuses writes with `503`.

### Server-Sent Events Stream (`/api/stream/events`)
The stream uses `EventSourceResponse` from `sse-starlette`. Each response has `Cache-Control: no-store`, `X-Accel-Buffering: no` and the `Content-Security-Policy` of the app.

- **Init event**: The first event has the data `{"type":"init"}`. Its `id` is the rowid where the stream starts. Thus a browser that got no item can continue from that point.
- **Item events**: Each item that the store gets after that point comes as one event. The data is the item as JSON. The `id` is the SQLite `rowid` of the item, because the rowid gives the store order. The item `id` is text, and `published_at` is the time at the source, so neither gives that order. The service reads the store each 10 s.
- **Ping**: Every 15 s (`STREAM_PING_SECONDS`), the stream sends an event named `ping` with the data `{"type":"ping"}`. It sends no comment line. The Cloudflare edge stops a proxied request that sends no data for 125 s, so the ping keeps an idle stream open.
- **Timeline page**: Each time the stream opens, also after a reconnection, the page loads `/api/activities` again and merges the cards of the list and of the stream by activity id. Thus a reconnection shows each activity stored during the gap, and no card is lost or doubled. The mark beside the title reads `Live` while the connection is open and a stream event came within three ping intervals. It reads `Not live` when none came, and at once when the connection is lost.
- **`Last-Event-ID`**: A browser that connects again sends the last `id` that it got in the `Last-Event-ID` header. The stream then sends each item stored after that rowid, oldest first, and continues. An id above the newest rowid comes from a replaced store, for example a restore from backup. Then the stream starts after the newest item. A value that is not an integer of 0 or more gets `422`.
- **Shutdown**: When uvicorn starts to shut down, each stream ends with its last chunk. The browser then connects again with `Last-Event-ID`.
- **Rowid stability**: `VACUUM` can change the rowids of a table that has no `INTEGER PRIMARY KEY` (https://www.sqlite.org/lang_vacuum.html). The service does not run `VACUUM`. Do not run it on `/data/events.db`.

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

### PostgreSQL 18 on CloudNativePG (`pixelfed-db`)
The hosted deployment runs PostgreSQL 18 on CloudNativePG for `pixelfed-db`.
It stores relational data for Pixelfed, including users, posts, media records, follower relationships, and ActivityPub delivery logs.
The Cluster `pixelfed-db` runs two instances, a primary and a replica, on two nodes (#109).
A required node affinity keeps them off the control-plane node, and a required pod anti-affinity on `kubernetes.io/hostname` keeps them apart.
Each instance has its own 10Gi volume of class `local-path-retain`, and the replica streams the data from the primary.
The replication is asynchronous: when the node of the primary fails, the operator promotes the replica, and the last transactions can be lost.
`primaryUpdateMethod: switchover` moves the primary to the replica before the operator restarts the old primary.
The operator does the same when the node of the primary is drained. The drained instance starts again only on its own node.
While one instance is down, the primary keeps the WAL that the instance needs, and `local-path-retain` enforces no size limit.
NetworkPolicies `pixelfed-db` and `pixelfed-db-replication-egress` open TCP 5432 (replication) and TCP 8000 (isolation check) between the instances.
They are two policies, because the cluster refuses a policy that has the type `Ingress` and an egress rule.
To move the primary by hand, run `kubectl cnpg promote pixelfed-db <instance> -n danielpetty-com-pixelfed`, where `<instance>` is the ready replica.
Then `kubectl -n danielpetty-com-pixelfed get clusters.postgresql.cnpg.io pixelfed-db` shows two ready instances and the new primary.
The path `/api/service/health-check` reads no database. To prove that Pixelfed reads the database, request `https://pixelfed-danielpetty-com.example.com/<random-name>`, with a name of 8 lowercase letters that no user has: the answer is 404 when Pixelfed reads the database, and a 5xx status when it cannot.
The local Compose development stack runs PostgreSQL 19 on `postgres:19-alpine`.

### Valkey on the Cluster (`pixelfed-valkey`)
The hosted deployment runs Valkey on the cluster for `pixelfed-valkey`.
It provides key-value caching, session state, and the queue backbone for Laravel Horizon workers.
The local Compose development stack runs Valkey on `valkey/valkey:8-alpine`.

### Pixelfed Web on the Cluster (`pixelfed-web`)
The hosted deployment runs Pixelfed web pods on the cluster in namespace `danielpetty-com-pixelfed`.
Traffic routes to `pixelfed-danielpetty-com.<domain>` through Traefik and Cloudflare Access.
Federation is disabled (`ACTIVITY_PUB=false`) on this temporary host.
The move to the final domain will be a new installation.
The workload persists uploads and setup markers to PVC `pixelfed-storage` on `longhorn` (20Gi).
Database migrations only move forward.
A downgrade after a migration requires a point-in-time restore (#34).
The database goes to the object store of the cluster with the Barman Cloud plugin (WAL and the last 7 daily base backups), and the media claim goes there with K8up (a daily backup, 7 daily and 4 weekly snapshots). `README.md` ("Backup and Restore") holds the restore steps.
Operators must keep an offline copy of `APP_KEY` from `danielpetty-com-pixelfed.pixelfed-app-key` in `danielpetty-com-secrets`.
All four Pixelfed containers (web, horizon worker, scheduler and the setup Job) run with `readOnlyRootFilesystem: true`, so each write lands in a volume.
The web container has `emptyDir` volumes at `/etc/apache2`, `/etc/php`, `/run`, `/tmp`, `/shared/proxy/conf.d` and `/var/log/apache2`, and the `app/public` folder of the storage volume at `/var/www/public/storage`.
The init container `init-config` copies the base Apache and PHP configuration into the volumes at `/etc/apache2` and `/etc/php` and makes the folders below `/run`, because an empty volume hides the files that the image ships.

### Pixelfed Horizon Worker on the Cluster (`pixelfed-horizon`)
The hosted deployment runs the Laravel Horizon queue worker via `gosu www-data php artisan horizon` with `replicas: 1`.
It processes background jobs such as the thumbnail of each upload.
It keeps each photo and video as the owner uploads it (`PF_OPTIMIZE_IMAGES=false`).
Its memory limit is 4Gi, because the thumbnail of one photo needs about 6 MiB for each megapixel.
The worker mounts the shared `pixelfed-storage` volume at `/var/www/storage`.
It mounts an `emptyDir` at `/tmp`, because its root file system is read-only.
Liveness probes check process health using `gosu www-data php artisan horizon:status`.

### Pixelfed Scheduler on the Cluster (`pixelfed-scheduler`)
The hosted deployment runs the Laravel scheduler via `gosu www-data php artisan schedule:work` with `replicas: 1` and strategy `Recreate`.
It runs periodic background tasks and cron jobs as a singleton Deployment.
It mounts an `emptyDir` at `/tmp`, because its root file system is read-only.
The setup Job `pixelfed-setup` mounts `emptyDir` volumes at `/var/www/public`, where `php artisan storage:link` writes its link, and at `/tmp`.

### Gallery on the Cluster (`pixelfed-tiler`, `/gallery/`)
The gallery is the Kustomize component `k8s/pixelfed/gallery`. It adds no Service.
The CronJob `pixelfed-tiler` runs `tile.php` in the Pixelfed image each 5 minutes, as user `www-data` with a read-only root file system.
libvips writes a Deep Zoom pyramid and a preview of each photo into `storage/app/public/tiles` on the volume `pixelfed-storage`.
The work of one photo is in `storage/app/tiler-work`, which the web server does not show, and moves to the tiles folder when it is complete.
The tiler also writes `accounts.json`: Pixelfed stores the files of an account below `m/_v2/<account id>`, and the list holds these ids. It writes `sizes.json` beside it: the width and the height of each photo under the path of its descriptor with no folder and no extension. The page reads the list before the previews load, so a tile has its final box at its first layout. A tile with no entry has the ratio 3:2.
The web container mounts the ConfigMap `pixelfed-gallery-site` at `/var/www/public/gallery`, and Apache serves it at `/gallery/`.
The ConfigMap also holds the CSS files of the design base (README.md, "Design Base of the Pages"). A key of a ConfigMap has no folder, so the font files are in the ConfigMap `pixelfed-gallery-fonts`, which the container mounts at `/var/www/public/gallery/fonts`. Thus the page loads its look from the same host.
The page reads `accounts.json` and then the public posts of each account from the Pixelfed API of the same host
(`/api/pixelfed/v1/accounts/<id>/statuses`). It shows the tiles with OpenSeadragon.
It does not use `/api/v1/accounts/lookup`, which Pixelfed limits to 50 calls each day for one address.
The route `/storage/tiles` has no `media-cache`, so the 404 of a photo with no tiles yet does not stay in a cache.
The route `/gallery` sets `Cache-Control: private, no-cache`. The files of the page have fixed names, so each load asks the origin, and a change of the page shows at once. Cloudflare replaces `no-cache` alone with a browser time of 8 hours on a style sheet or a script.

---

## 5. Security & Isolation Model

1. **Non-Root Containers**: Services run as dedicated unprivileged users (`appuser` with UID 1001 in `event-stream`).
2. **Network Isolation**: All internal container communications occur on the isolated Docker bridge network `fediverse-net`. In local development, services publish loopback ports on `127.0.0.1`.
3. **Scoped Secrets**: The Pixelfed containers read only `pixelfed.env` (mounted at `/var/www/.env`, which holds the generated `APP_KEY`) and the database credentials. They do not get the stack `.env` file, so the Event Stream `GITHUB_TOKEN` stays out of Pixelfed.
4. **Bounded Input Truncation**: Harvester content buffers are capped at 500 characters to prevent database bloat and memory exhaustion.
5. **Cluster Backups**: K8up sends a consistent copy of the event store and the files of `pixelfed-storage` to the object store of the cluster each day. The Barman Cloud plugin of CloudNativePG sends the WAL and a daily base backup of `pixelfed-db`. A daily job of dan-petty/homelab copies the backup buckets to a NAS outside the cluster. A monthly test restores each backup. `README.md` ("Backup and Restore") gives the times, the retention and the restore steps.
6. **Content-Security-Policy**: The `event-stream` app sets the policy on each of its own responses (`src/security.py`). Thus the policy holds behind Traefik on k3s, or with no proxy. Pixelfed does not get it. The policy allows scripts, styles and fonts from the same origin only, because the app serves each file of its pages, also the font files of the design base. It allows no inline script or style.
7. **Output Escaping**: The timeline puts activity text into the page with `textContent` only, and it makes a link only for an `http:` or `https:` URL. The ActivityPub Note escapes the title, content and URL before it puts them into its HTML `content`. Jinja2 templates with autoescape render the timeline page and the note page, so a setting or a note cannot add markup to them.
8. **Private Metrics Port**: The `event-stream` service serves its Prometheus metrics on port 9090, not on the app port 8000. Traefik routes port 8000 to the app, so the app has no `/metrics` route. No proxy routes port 9090, and Compose maps it to no host port.

---

## 6. Dependencies and Failure Modes

The hosted `event-stream` service relies on the following infrastructure components:

| Dependency | Purpose | Failure Mode | Impact and Recovery |
|---|---|---|---|
| Cloudflare Tunnel | Public ingress | Tunnel disconnects | Edge returns 502. Tunnel reconnects automatically. |
| Traefik Ingress | Ingress routing | Controller pod fails | Traffic stops. Kubernetes restarts Traefik daemon. |
| Longhorn Volume | SQLite storage | Volume mount failure | The pod stays in `ContainerCreating`. The data stays in two copies on the storage nodes, and in the daily backup. |
| External Secrets | Secret sync | Operator fails | Pod waits for Secret. Sync resumes when operator recovers. |
| Upstream Feeds | Event sources | Network timeout or 5xx | Harvester retries next tick. Alert fires after 1 hour. |
| CoreDNS | DNS egress | DNS failure | Harvester egress fails. Health probes continue to pass. |

---

## 7. Architecture Exceptions

This section records architectural exceptions approved for the hosted deployment:

- **RL1 (Single Replica and No PodDisruptionBudget)**:
  The `event-stream` Deployment specifies `replicas: 1` and does not configure a PodDisruptionBudget.
  The service uses an embedded SQLite database on a `ReadWriteOnce` `longhorn` volume.
  SQLite does not support concurrent multi-pod writers.
  A PodDisruptionBudget on a single-replica workload blocks voluntary node drains.
  The RL1 exception records this constraint.

- **WK1 (In-Process Harvester Background Task)**:
  The `ActivityHarvester` runs as an asynchronous background task inside the FastAPI application process.
  The architecture does not use a separate worker pod or a distributed task queue.
  This design keeps resource usage low for a personal workload.
  The WK1 exception records this in-process worker model.

- **SC1 (Pixelfed Root Entrypoint)**:
  The Pixelfed image entrypoint starts as root to change file ownership and render templates into `/etc`.
  The root file system of each Pixelfed container is read-only (`readOnlyRootFilesystem: true`), and every write lands in an `emptyDir` volume or in the storage volume.
  The container drops all capabilities except `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `SETGID`, and `SETUID`.
  Namespace `danielpetty-com-pixelfed` enforces Pod Security `baseline` to admit this workload.

- **ST6 (Pixelfed Shared ReadWriteOnce Volume)**:
  Pixelfed web and worker pods share one ReadWriteOnce persistent volume claim `pixelfed-storage`.
  Image resizing and upload pipelines require shared local filesystem access across pods on the node.

- **WK2 (Pixelfed Scheduler as a Deployment with Recreate Strategy)**:
  The Laravel scheduler runs as Deployment `pixelfed-scheduler` using `gosu www-data php artisan schedule:work` with `replicas: 1` and strategy `Recreate`.
  Running a CronJob each minute would start 1,440 pods per day and invoke the container root entrypoint repeatedly.
  The Deployment with `Recreate` strategy ensures exactly one scheduler instance runs without duplicate job execution during rollouts.

---

## Local Development

Docker Compose provides the local development stack for testing on a workstation.
Services publish ports directly to loopback (`127.0.0.1`):
- `event-stream` listens on `http://127.0.0.1:8000`
- `pixelfed-app` listens on `http://127.0.0.1:8080`

The data stores run PostgreSQL 19 (`postgres:19-alpine`) and Valkey (`valkey/valkey:8-alpine`). The PostgreSQL major does not match the hosted cluster, which runs PostgreSQL 18.
The stack has no TLS or reverse proxy.

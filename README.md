# danielpetty.com

[![CI](https://github.com/dan-petty/danielpetty.com/actions/workflows/ci.yml/badge.svg)](https://github.com/dan-petty/danielpetty.com/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

This is the source of my website, [danielpetty.com](https://danielpetty.com/), and of a small personal server that I run on Kubernetes. The server has two parts: an event stream that collects my public activity, such as GitHub merges and releases, and a [Pixelfed](https://pixelfed.org/) photo gallery. Both can speak [ActivityPub](https://www.w3.org/TR/activitypub/), the open standard behind Mastodon.

**What's live today:** GitHub Pages serves the website, and its list of recent work comes from the event stream. The rest of the server is still private, and federation is off until it moves to its final address ([Planned Public Addresses](#planned-public-addresses)). You can run all of it on your own computer with the [Local Development Stack](#local-development-stack).

---

## Overview & Capabilities

The front page is static, so it works even when the server is down (see [Front Page](#front-page)). The server has two parts:

1. **Personal Event Stream (`event-stream`)**:
   - **Activity Harvester**: Collects public activity: GitHub pushes (`PushEvent`), opened and merged pull requests (`PullRequestEvent`), and releases (`ReleaseEvent`) (`dan-petty`), RSS feeds of articles, and short notes.
   - **ActivityPub Actor (`@dan@danielpetty.com`)**: An ActivityStreams 2.0 outbox (`/users/dan/outbox`), actor discovery (`/users/dan`), and WebFinger (RFC 7033). Each object (`/objects/<id>`), activity (`/activities/<id>`) and note page (`/notes/<id>`) that the outbox emits resolves. The actor is read-only: it has no inbox, so you cannot follow it.
   - **Real-Time Stream**: Server-Sent Events (`/api/stream/events`) and JSON Feed v1.1 (`/feed.json`) syndication.
   - **Timeline**: A page that shows new events as they come in. A mark shows the state of the connection: "Connecting", "Live", or "Not live" with the time of the last reading in UTC. The page has the look of the design base (the section "Design Base of the Pages"), in a light and a dark form.
   - **Content-Security-Policy**: The app sets the policy on each of its responses, so the policy holds behind Traefik or on local development. It names no outside origin: the pages load each script, style sheet and font file from the app. The timeline shows activity text as text and links only `http:` and `https:` URLs.

2. **Pixelfed Image Server (`pixelfed-app`)**:
   - Photo-sharing platform for `pixelfed.danielpetty.com`. Federation is off until the move to that domain.
   - Background jobs run in Laravel Horizon (`pixelfed-worker`), and timed jobs in `pixelfed-scheduler`.
   - Backed by PostgreSQL 19 and Valkey.

---

## Architecture Diagram

```mermaid
graph TD
    Client["Client / Browser"] -->|"http://127.0.0.1:8000"| EventStream["Event Stream Service (FastAPI)"]
    Client -->|"http://127.0.0.1:8080"| PixelfedApp["Pixelfed App (PHP / Apache)"]

    subgraph "danielpetty.com Container Stack"
        subgraph "Personal Event Stream"
            EventStream --> Harvester["Activity Harvester (GitHub / RSS / Notes)"]
            EventStream --> EventDB[(Event Store / SQLite)]
        end

        subgraph "Pixelfed Stack"
            PixelfedApp --> PixelfedWorker["Pixelfed Worker (Horizon)"]
            PixelfedApp --> PixelfedCron["Pixelfed Scheduler"]
            PixelfedApp --> PixelfedDB[(PostgreSQL 19)]
            PixelfedApp --> PixelfedRedis[(Valkey)]
            PixelfedWorker --> PixelfedDB
            PixelfedWorker --> PixelfedRedis
        end
    end
```

---

## Hosted Deployment

The server runs on my k3s cluster at `danielpetty-com.<domain>`.

### Ingress & Traffic Flow
1. **Cloudflare Edge**: Terminates external TLS and routes requests through the Cloudflare wildcard tunnel (`*.<domain>`).
2. **Traefik Ingress**: Directs traffic from the `web` entrypoint to internal ClusterIP services based on hostname
   and path rules.
3. **Event Stream Service**: Receives HTTP traffic on port 8000. Traefik rate limit, body limit, and in-flight request
   middlewares protect public routes.
4. **Public feed**: `https://api.danielpetty.com/feed.json` takes a different way. An isolated Cloudflare tunnel sends it
   to the Gateway `public` of agentgateway, and the HTTPRoute `event-stream-feed` admits only `GET /feed.json`.
   `policy/public_route.rego` refuses a public route with another host or rule, and a second AgentgatewayPolicy beside it.
5. **Metrics**: Prometheus scrapes internal telemetry on private port 9090 from the `monitoring` namespace.

### GitOps & Delivery
- **Argo CD**: Application `danielpetty-com` synchronizes declarative manifests from path `k8s` on `main`.
- **Image Updater**: Monitors `ghcr.io/dan-petty/danielpetty.com/event-stream:main` and writes the latest digest
  directly into the Application state.
- **External Secrets Operator**: Syncs secrets from the `store` SecretStore in `danielpetty-com-secrets`.

### Real hosts
The manifests hold placeholder hosts under `example.com`. The environment gives the real hosts: the
services entry patches `APP_DOMAIN` in the ConfigMap `event-stream` and in the ConfigMap
`pixelfed-host`. `replacements` in `k8s/kustomization.yaml` copy each value into the Ingresses and the
probes, and the Pixelfed containers read it from the ConfigMap.

```yaml
patches:
  - target:
      kind: ConfigMap
      name: event-stream
    patch: |-
      - op: replace
        path: /data/APP_DOMAIN
        value: site.example.org
  - target:
      kind: ConfigMap
      name: pixelfed-host
    patch: |-
      - op: replace
        path: /data/APP_DOMAIN
        value: photos.example.org
```

### Secrets
The cluster makes `NOTE_API_KEY`, the Pixelfed `APP_KEY`, the Pixelfed Valkey password and the restic passwords of the event store backup and of the media backup one time.
Each value stays in the store namespace `danielpetty-com-secrets` and does not change.

A person types one value before the first sync, one time for each cluster, because no agent may see a token value: the Secret
`danielpetty-com.event-stream-typed` with the key `GITHUB_TOKEN`. The sync waits until it exists. An
empty value is valid. Run this command, type or paste the token (or nothing), and press Enter. The value stays out of the
shell history:

```bash
read -rs TOKEN && printf '%s' "$TOKEN" \
  | kubectl -n danielpetty-com-secrets create secret generic danielpetty-com.event-stream-typed \
      --from-file=GITHUB_TOKEN=/dev/stdin; unset TOKEN
```

### Rollback Runbook
To roll back a faulty release:
1. Revert the faulty commit on `main` and push the revert:
   ```bash
   git revert <commit-sha>
   git push origin main
   ```
2. The CI workflow builds and publishes a new image tag to GHCR.
3. Argo CD Image Updater detects the new image within about 2 minutes and updates the Application digest.
4. Verify deployment rollout:
   ```bash
   kubectl -n danielpetty-com rollout status deployment/event-stream
   ```

### Grafana Dashboards and SLO Rules

The SRE service dashboard and 28-day (`google-28d`) SLO rule specs live in `k8s/event-stream/dashboard.toml` and `k8s/pixelfed/dashboard.toml`. To regenerate both `<uid>.json` dashboards and `<uid>-rules.yaml` recording and burn-rate alert files:

```bash
make dashboards
```

Verify committed outputs have no drift and pass Grafana dashboard lint:

```bash
make dashboards-check
```

The generated dashboards are packaged into ConfigMaps `event-stream-dashboard` and `pixelfed-dashboard` (labelled `grafana_dashboard: "1"` with `grafana_folder: "dan-petty/danielpetty.com"`), and the rules are packaged into ConfigMaps `event-stream-alerts` and `pixelfed-alerts` (labelled `prometheus-rule: "true"`).

### Alerting

Every Prometheus alert rule sets `severity` (`warning` or `critical`) and links here. Run `make test-alerts` to execute `promtool test rules` locally.

| Alert | Severity | Cause | First response |
| --- | --- | --- | --- |
| `EventStreamHarvestStale` | `warning` | Source has no successful harvest in 1 hour. | Check `kubectl -n danielpetty-com logs deploy/event-stream` for GitHub API rate limits or RSS failures. |
| `EventStreamBurnRatePage*` / `Ticket*` | `critical` / `warning` | HTTP error ratio exceeds the 28-day 99.5% SLO burn-rate budget. | Inspect the `Event Stream` Grafana dashboard and Traefik/pod logs in `danielpetty-com`. |
| `PixelfedWebUnavailable` | `critical` | `deploy/pixelfed-web` has 0 available replicas for 5 minutes. | Check `kubectl -n danielpetty-com-pixelfed describe deploy/pixelfed-web` and pod logs. |
| `PixelfedDatabaseDown` | `critical` | CloudNativePG `pixelfed-db` collector is unreachable for 5 minutes. | Check `kubectl -n danielpetty-com-pixelfed get pods,clusters.postgresql.cnpg.io` and CNPG operator logs. |
| `PixelfedWalArchivingFailed` | `warning` | Barman Cloud WAL archival failed for `pixelfed-db`. | Verify SeaweedFS object store connectivity and `object-store-backup` credentials in `danielpetty-com-pixelfed`. |
| `PixelfedBurnRatePage*` / `Ticket*` | `critical` / `warning` | HTTP error ratio exceeds the 28-day 99.5% SLO burn-rate budget. | Inspect the `Pixelfed` Grafana dashboard and `pixelfed-web` / `pixelfed-db` logs. |

---

## Local Development Stack

Docker Compose provides the local development stack for testing on a workstation.

### 1. Prerequisites
- Docker Engine 24.0 or later, with Docker Compose v2.

The dev container (`.devcontainer/devcontainer.json`) needs only a container engine on the workstation. It has the
programs for the stack, `make test`, `make lint` and the page tests. It does not have `conftest`, `kustomize`,
`promtool` and `devops`, which the other targets of the `Makefile` use.

In the dev container, `docker` runs Podman and `docker compose` runs podman-compose. Podman starts the health checks
after the `start_period` of a service. So `pixelfed-app` and `pixelfed-worker` show `starting` for 5 minutes, and then
`healthy`. The services do not start again with the dev container: run `make up` again after each start of it. On an
arm64 computer, Podman in the dev container runs no health checks and `make up` does not end. Use Docker on the
workstation there.

### 2. Configuration
Copy the two example configuration files:

```bash
cp .env.example .env
cp pixelfed.env.example pixelfed.env
```

`.env` holds the stack settings. Update these values:
- `DB_PASSWORD`: Set a secure PostgreSQL database password.
- `GITHUB_TOKEN`: (Optional) GitHub Personal Access Token to avoid unauthenticated rate limits.
- `NOTE_API_KEY`: Bearer token for `POST /api/notes`. While it is empty, the service refuses note writes.

The event stream does not start without `APP_DOMAIN`. [services/event-stream/README.md](services/event-stream/README.md#settings) lists each event stream setting.

`pixelfed.env` holds the Pixelfed settings (Laravel `.env`). Keep `APP_KEY` empty. Docker Compose mounts the file at `/var/www/.env` in the Pixelfed containers.

### 3. Start the Full Stack
Launch all services in the background:

```bash
make up
```

On the first start, `pixelfed-app` generates `APP_KEY`, writes it into `pixelfed.env` and runs the database migrations. Keep a copy of `pixelfed.env` with your backups.

Verify service health. `pixelfed-app` shows `healthy` when the first-time setup is complete:

```bash
make status
```

### 4. Upgrade an Old Local Database Volume

`pixelfed-db` runs PostgreSQL 19. From version 18, the official image keeps its data in
`/var/lib/postgresql/<major>/docker`, so the volume `postgres_data` mounts `/var/lib/postgresql`.
An old local volume holds the data of the old major version at its root. PostgreSQL 19 does not start with that
data: the container stops with status 1 and prints
`there appears to be PostgreSQL data in: /var/lib/postgresql`. The steps below dump the old data,
remove the old volume and load the dump into the new database.

1. Run these commands in one shell in the repository root. The shell
   reads the database credentials from `.env`, so no password goes into the text or the shell history:

   ```bash
   set -a; . ./.env; set +a
   docker volume ls --filter name=postgres_data
   VOLUME=<the volume name that the command prints>
   ```

   Docker Compose adds the name of the project to the volume, for example
   `danielpettycom_postgres_data`.

2. Stop the stack, start the old database server on the volume at the old path, and dump the
   database. Use the major version of the image that made the volume:

   ```bash
   docker compose down
   docker run -d --name pixelfed-db-old \
     -v "$VOLUME:/var/lib/postgresql/data" \
     postgres:17-alpine
   until docker exec pixelfed-db-old pg_isready --quiet --host=127.0.0.1; do sleep 1; done
   docker exec pixelfed-db-old \
     pg_dump --username="$DB_USERNAME" --dbname="$DB_DATABASE" > postgres_data.dump
   ```

   When the server does not start, press Ctrl+C and read `docker logs pixelfed-db-old`.

3. Check that the dump is complete. The output holds the line
   `-- PostgreSQL database dump complete`:

   ```bash
   tail -n 5 postgres_data.dump
   ```

   When the line is absent, stop here: the dump is not complete, and the old volume stays as it is.

4. Remove the old server and the old volume. PostgreSQL 19 makes a new volume with its own layout:

   ```bash
   docker rm --force pixelfed-db-old
   docker volume rm "$VOLUME"
   ```

5. Start `pixelfed-db` alone, with an empty volume, and wait until it is healthy:

   ```bash
   docker compose up --wait pixelfed-db
   ```

6. Load the dump into the new database:

   ```bash
   docker compose exec -T pixelfed-db \
     psql --set=ON_ERROR_STOP=1 --username="$DB_USERNAME" --dbname="$DB_DATABASE" < postgres_data.dump
   ```

7. Start the full stack, and check the data and the health of each service. Delete `postgres_data.dump`
   when the stack is right.

   ```bash
   make up
   make status
   ```

### 5. Create the Pixelfed Admin Account
Create your initial admin account. The command asks for the account details. Answer `yes` to make the account an admin:

```bash
docker compose exec -u www-data pixelfed-app php artisan user:create
```

The section "Admin Account Creation" below gives the rule for each answer.

---

## Hosted Pixelfed on Kubernetes

Pixelfed runs on the cluster in namespace `danielpetty-com-pixelfed`.
Traffic routes to `pixelfed-danielpetty-com.<domain>` through Traefik and Cloudflare Access.
Federation is disabled (`ACTIVITY_PUB=false`) on this temporary host.
The move to the final domain will be a new installation.

### 1. Admin Account Creation
Create the initial administrator account on the cluster:

```bash
kubectl -n danielpetty-com-pixelfed exec -it deploy/pixelfed-web -- gosu www-data php artisan user:create
```

The command does not check the answers. Give these values:

| Question | Answer |
| --- | --- |
| Name | The display name, for example `Daniel Petty`. 30 characters at most. |
| Username | The short name of the account, for example `dan-petty`. It has 2 to 30 letters and digits, and at most one dash, period or underscore inside. Do not give the handle with the host (`name@host`): the pages of such an account return 404. |
| Email | The address for the login. |
| Make this user an admin? | `yes` |
| Manually verify email address? | `yes`. This stack sends no mail. |

To correct a user name or a name, log in and open `/i/admin/users/edit/<user id>`. Do not delete the account to make it again:
the new account gets the next user id, and personal access keys work for each account because the OAuth client ids
start at 100000.

### 2. Portfolio Settings
Pixelfed is set up as a photography portfolio. `k8s/pixelfed/settings/.env` holds each setting.
The page Admin > Settings has no effect (`ENABLE_CONFIG_CACHE=false`). To change a setting, change the file.

- **Photos**: Pixelfed keeps each file as you upload it (`PF_OPTIMIZE_IMAGES=false`). It does not scale the photo,
  encode it again or remove its metadata. Export the size that a visitor must get.
- **Location**: The file keeps its GPS position. Remove the position on export when a place must stay private,
  for example a nest site.
- **Formats**: JPEG, PNG, GIF, WebP, AVIF and MP4 video.
- **Videos**: Pixelfed does not encode a video. Export MP4 with H.264, which each browser can play.
- **Limits**: One file can have 1 GiB. One post can have 20 files. The account has no storage limit.
  The volume `pixelfed-storage` has 20Gi.
- **Upload path**: Cloudflare refuses a request above 100 MB, and each browser upload goes through Cloudflare.
  A larger file has no upload path at this time (#87).
- **Worker memory**: Horizon makes a 640 x 640 thumbnail of each photo. The job needs about 6 MiB for each
  megapixel: 419 MiB for 45 megapixels, 907 MiB for 120 megapixels and 1232 MiB for 192 megapixels.
  The memory limit of Horizon is 4Gi.

A visitor with no account can open these pages:

| Page | Path | Content |
| --- | --- | --- |
| Gallery | `/gallery/` | Photos and videos. A photo opens in a viewer with deep zoom that fills the window (the section "Gallery"). |
| Portfolio | `/i/portfolio/<user>` | Photos only. The Masonry layout keeps each aspect ratio and opens a lightbox with zoom and pan on the full file. |
| Profile | `/<user>` | Photos and videos, with square thumbnails. |
| Hashtag | `/discover/tags/<tag>` | Each public post with the hashtag. Use hashtags as categories, for example `#wildlife`, `#panorama` and `#timelapse`. |
| Collection | `/c/<id>` | A set of photos and videos that the owner makes. |

After the account exists, the owner turns the Portfolio page on. This is a one-time step in the browser:

1. Log in and open `/i/portfolio/settings`.
2. On the tab Configure, set Portfolio Enabled to on.
3. On the tab Customize, set Layout to Masonry and Color Scheme to dark.

Each tile of the Portfolio page loads the full file, so a page of large files is slow. The Gallery loads tiles.

### 3. Gallery
The gallery is the page `/gallery/` on the host of Pixelfed. It shows the public photos and videos of each account:
the 960 newest posts of an account at most. To show only one account, put its user name into the attribute
`data-account` of `k8s/pixelfed/gallery/site/index.html`.

- **Look**: The page has the look of the design base (the section "Design Base of the Pages"). It has a light and a
  dark form and follows the color setting of the visitor. The viewer is dark in both forms: while it is open, the
  page has the dark form of the base, and at the close the page gets back the form that it had. `k8s/pixelfed/gallery/site/gallery.css` holds only the rules
  that the base does not give. The faces come from the same host.
- **Rows**: The previews are in rows that fill the width of the window. Each preview shows in full, and a panorama
  alone in a row is lower than the other rows. The height that a row aims at grows with the window, from 180 px on a
  phone to 380 px in a window of 3125 px or more. When the rows change, the first preview in view stays at its place.
- **Photos**: A click opens a viewer that fills the window. The viewer loads tiles (OpenSeadragon). The visitor can
  zoom to the full size of a large photo, and the browser loads only the part in view.
- **Panoramas**: A photo with an aspect ratio of 2.5 or more opens at the full height of the window. The visitor pans along it.
- **Videos**: A video plays in the player of the browser, from the file that the owner uploaded.
- **Fullscreen**: Use the button Fullscreen or the key `f`. The arrow keys go to the next and the previous item.
  An iPhone has no fullscreen for a page, only for a video.
- **Categories**: The hashtags of the posts are the filters of the page.
- **GIF**: A GIF shows as a plain image with no tiles. An animated WebP gets tiles of its first frame.
- **Report a mistake**: The link in the footer opens an issue of this repository with the name and the path of the
  page. It does not give the host, because the host is private and an issue is public.

The CronJob `pixelfed-tiler` runs each 5 minutes in the Pixelfed image (`k8s/pixelfed/gallery/tiler/tile.php`).
It reads a photo below `storage/app/public/m` when the file is 2 minutes old, and writes a Deep Zoom pyramid and a
preview into `storage/app/public/tiles`. Thus a new photo has its tiles after 7 minutes at most. Until then, the viewer
shows the full file. The tiler also writes `accounts.json`, the list of the accounts that have files. The page reads it. It also writes `sizes.json`, with the width and the height of each photo under the path of the photo with no extension, so the page gives a tile its ratio before its preview loads. A tile with no entry has the ratio 3:2 until its preview loads.
The tiler removes the tiles of a photo that Pixelfed deleted, and makes new tiles for a file that changed.

- **Tiles**: JPEG with quality 90, in sRGB, with no metadata. They need about as much space as the photos:
  85 MiB for a photo file of 72 MiB.
- **Work**: The tiles of a photo of 192 megapixels need 5 seconds and 0.4 GiB of memory. A photo that EXIF turns needs 8 seconds.
- **A photo that fails**: The Job of that run fails, and its log names the file. The other photos get their tiles.
  The photo keeps a marker `<name>.failed` in the tiles folder, and the tiler tries it again after one day.
  Delete the marker to try again at the next run.
- **OpenSeadragon**: The page loads it from cdnjs with an integrity value. Renovate updates the version and the value.
- **Cache**: The tiles have no cache header from this stack, and Cloudflare uses its default times.
  The files of the page have `Cache-Control: private, no-cache`, so a change of the page shows at the next load.
  `k8s/pixelfed/gallery/ingress.yaml` gives the reasons.

Run the tests with `make test-gallery-page` and `make test-gallery-tiler`. `make test` checks the style sheet and
the component classes of the page.

### 4. Operational Considerations
- **Offline APP_KEY**: Keep an offline copy of `APP_KEY` from Secret `danielpetty-com-pixelfed.pixelfed-app-key` in `danielpetty-com-secrets`. A restore requires this key ("Backup and Restore").
- **Database Migrations**: Schema migrations only move forward. A downgrade after a migration requires a point-in-time restore ("Backup and Restore").
- **Updates**: Renovate updates the image of Pixelfed. The update check of the admin page cannot reach its server, because the pods
  have no public egress. Thus its warning is off (`INSTANCE_SOFTWARE_UPDATE_DISABLE_FAILED_WARNING`), and the page always shows the
  version as the latest.
- **OAuth and API Access**: The Job `pixelfed-setup` makes the OAuth keys and one OAuth client. The OAuth client ids
  start at 100000, so no client id equals an account id and each account can use a personal access key. The newest
  active personal client issues the personal access keys (Settings > Applications). A revocation of a client stops
  each key that the client issued.
- **Architecture Exceptions**:
  - The image entrypoint starts as root to adjust file ownership.
  - The container requires a writable root filesystem for template rendering.
  - The namespace enforces Pod Security `baseline`.
  - Web and worker pods share one ReadWriteOnce volume `pixelfed-storage` on one node.

#### Live-host OAuth Client Migration
After the merge, an agent runs these steps one time on the live host, with at most 1 retry for each command. Each command runs in the pod of `deploy/pixelfed-web`. A second agent in a separate session compares the output of the last step with this section and posts one comment; when the check fails, the first agent stops and comments the evidence:

```bash
# Move the client sequence with the statement of the Job.
kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute="DB::statement('SELECT setval(\'oauth_clients_id_seq\', GREATEST(100000, (SELECT COALESCE(MAX(id), 0) + 1 FROM oauth_clients)), false)');"
# Make the client that issues the personal access keys.
kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan passport:client --personal --silent --no-interaction --name "Personal access keys" --provider users
# Forget the cached client id, so Pixelfed picks the new client.
kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan cache:forget pf:passport:personal-access-client-id:users
```

The sequence statement moves `oauth_clients_id_seq` to the larger of 100000 and the largest client id plus one, so the
new client gets an id of at least 100000 and no client id equals an account id.

Pixelfed keeps the id of the personal client in the cache key `pf:passport:personal-access-client-id:users` and uses it
while that client is active. When the key is absent, Pixelfed picks the newest active personal client, so the forget
moves each new personal access key to the new client.

Client 2 stays active, and each key that exists now keeps working. Do not revoke client 2: a revocation stops each key
that client 2 issued.

Last, the agent makes one test key of the account and reads the client of that key in the same command. The command prints the client id and no part of the key, and it revokes the key at once:

```bash
kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='$result = App\Models\User::find(1)->createToken("client-check"); echo $result->token->client_id; $result->token->revoke();'
```

The output is at least 100000. The test key is revoked, so no key stays after the check.

Then the agent proves that the revoke ran. This command prints only the count of keys with the name `client-check` that are not revoked:

```bash
kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='echo DB::table("oauth_access_tokens")->where("name", "client-check")->where("revoked", false)->count();'
```

The output is 0. When it prints another number, the agent runs the revoke one more time with this command, then runs the count command again:

```bash
kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- gosu www-data php artisan tinker --execute='DB::table("oauth_access_tokens")->where("name", "client-check")->update(["revoked" => true]);'
```

When the second count is not 0, the agent stops, files the item with `devops roadmap intake` and comments the two counts on it. The agent makes no third revoke.

### 5. Backup and Restore

The backups go to the object store of the cluster, with the key pair of Secret `object-store-backup` of each namespace. A daily job of dan-petty/homelab copies each bucket to a NAS outside the cluster.

- **Event store.** Bucket `backups-danielpetty-com`, `k8s/event-stream/backup.yaml`.
- **Pixelfed.** The database and the media volume go to bucket `backups-danielpetty-com-pixelfed`, `k8s/pixelfed/backup.yaml`.

| Data | Tool | When (UTC) | Kept |
| :--- | :--- | :--- | :--- |
| Event store `/data/events.db` (claim `event-stream-data`) | K8up (restic): `Schedule` `event-stream-backup` stores the output of `python -m src.backup` | Backup each day at 03:00, prune each day at 05:00, check each Sunday at 06:00 | The last snapshot of each of 7 days, of each of 4 weeks and of each of 3 months |
| Database `pixelfed-db` | Barman Cloud plugin of CloudNativePG: the WAL goes to the store at once, and `ScheduledBackup` `pixelfed-db-daily` takes a base backup | Each day at 02:30 | The last 7 daily base backups and their WAL, so a restore reaches back 6 to 7 days (`retentionPolicy: 6d` of `ObjectStore` `pixelfed-db-store`) |
| Media claim `pixelfed-storage` | K8up (restic): `Schedule` `pixelfed-storage` | Backup each day at 03:00, prune each day at 05:00, check each Sunday at 06:00 | The last snapshot of each of 7 days and of each of 4 weeks |

The event store claim, the Valkey claim and the database claim have no K8up annotation, because a file copy of a running database is not consistent. For the event store, K8up runs `python -m src.backup` in the `event-stream` container (annotation `k8up.io/backupcommand` of the pod). The command makes a consistent copy with the online backup API of SQLite in `/tmp`, writes it to stdout and deletes it. When it fails, the backup job fails. The Job `pixelfed-setup` applies the migrations at each new Pixelfed version, and a migration only goes forward: a bad migration needs the database restore below.

- **Wait for the store**: Each K8up pod starts with the init container `wait-for-object-store` of its `PodConfig` (`event-stream-backup` or `pixelfed-backup`). It waits up to 300 s for TCP 8333 of the object store. The network policy admits a new pod only at its next sync, and restic stops on the first refused connection. `make k8s-policy` fails when a K8up `PodConfig` sets no init container `wait-for-object-store`. It also fails when a K8up job reads no `PodConfig`, or names a `PodConfig` that the render does not hold in its namespace.
- **`lost+found`**: The root of an ext4 volume holds `lost+found`, which only root can read, so restic counts 2 errors for it. `PodConfig` `pixelfed-backup` sets `RESTIC_EXCLUDE=/data/*/lost+found`, which leaves out only that directory at the root of each claim.
- **Restic password**: The cluster makes Secret `backup-restic` one time in each of the two namespaces (`k8s/event-stream/secrets.yaml`, `k8s/pixelfed/secrets.yaml`). A person keeps a copy of each `password` outside the cluster and the workstation, next to the offline copy of `APP_KEY`. A restic repository cannot be read without it.
- **Check**: `kubectl -n danielpetty-com-pixelfed get backups.postgresql.cnpg.io` lists a base backup in phase `completed` that is less than 26 hours old, and `kubectl -n danielpetty-com-pixelfed get backups.k8up.io` lists a completed media backup of the same age. `kubectl -n danielpetty-com get backups.k8up.io` lists the backup of the event store. The condition `ContinuousArchiving` of the Cluster is `True` also for a Cluster with no archive, so it proves nothing alone: the `Backup` list, and a first and a last archived WAL in `kubectl cnpg status pixelfed-db -n danielpetty-com-pixelfed`, prove the archive.

#### Restore the Event Store

The snapshot holds one file, `/danielpetty-com-event-stream.db`. K8up writes it into the claim beside the store and overwrites nothing. A one-off pod then checks the file and puts it in the place of the store. For a drill, restore into a scratch claim and read the counts there, with no change of `replicas`.

1. Stop the service: merge a commit that sets `replicas: 0` in `k8s/event-stream/deployment.yaml`. Argo CD reverts a manual scale. Wait until `kubectl -n danielpetty-com get pods` shows no `event-stream` pod.
2. Apply this `Restore`, and wait until `kubectl -n danielpetty-com get restores.k8up.io` shows `Succeeded`. To restore an older snapshot, set `spec.snapshot` to an ID from `kubectl -n danielpetty-com get snapshots.k8up.io`. For a drill, name the scratch claim and add `podSecurityContext` with `fsGroup: 1001`.

   ```yaml
   apiVersion: k8up.io/v1
   kind: Restore
   metadata:
     name: event-stream-restore
     namespace: danielpetty-com
   spec:
     podConfigRef:
       name: event-stream-backup
     restoreMethod:
       folder:
         claimName: event-stream-data
     backend:
       repoPasswordSecretRef:
         name: backup-restic
         key: password
       s3:
         endpoint: http://seaweedfs-s3.object-store.svc.cluster.local:8333
         bucket: backups-danielpetty-com
         accessKeyIDSecretRef:
           name: object-store-backup
           key: accessKey
         secretAccessKeySecretRef:
           name: object-store-backup
           key: secretKey
   ```

3. Apply this pod, and read `kubectl -n danielpetty-com logs pod/event-stream-restore`. The log gives the number of rows. A failed check stops the pod before it changes the store. The pod renames the old store and its `-wal` and `-shm` files to `before-restore.db*`. A new database file with the WAL file of an old one becomes corrupt ([SQLite, section 1.4](https://www.sqlite.org/howtocorrupt.html)), so no old file keeps the name.

   ```yaml
   apiVersion: v1
   kind: Pod
   metadata:
     name: event-stream-restore
     namespace: danielpetty-com
   spec:
     restartPolicy: Never
     automountServiceAccountToken: false
     securityContext:
       runAsNonRoot: true
       runAsUser: 1001
       runAsGroup: 1001
       seccompProfile:
         type: RuntimeDefault
     containers:
       - name: restore
         # The image with the digest that the Deployment names. This command prints it:
         # kubectl -n danielpetty-com get deployment event-stream -o jsonpath='{.spec.template.spec.containers[0].image}'
         image: ghcr.io/dan-petty/danielpetty.com/event-stream@sha256:<digest>
         securityContext:
           allowPrivilegeEscalation: false
           readOnlyRootFilesystem: true
           capabilities:
             drop: ["ALL"]
         volumeMounts:
           - name: data
             mountPath: /data
         command:
           - python
           - -c
           - |
             import sqlite3
             from pathlib import Path

             data = Path("/data")
             new = data / "danielpetty-com-event-stream.db"
             db = sqlite3.connect(f"file:{new}?mode=ro&immutable=1", uri=True)
             assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
             print(db.execute("SELECT count(*) FROM activities").fetchone()[0], "rows")
             db.close()
             for suffix in ("", "-wal", "-shm"):
                 old = data / f"events.db{suffix}"
                 if old.exists():
                     old.rename(data / f"before-restore.db{suffix}")
             new.rename(data / "events.db")
     volumes:
       - name: data
         persistentVolumeClaim:
           claimName: event-stream-data
   ```

4. Delete the pod and the `Restore`. Start the service: merge a commit that sets `replicas: 1`. Delete the `before-restore.db*` files when the timeline is right.

#### Restore the Database

Recover into a new Cluster. Never recover over `pixelfed-db`: the live claim keeps its data. Set `targetTime` to a time before the bad migration, in UTC, and remove the `recoveryTarget` block to recover to the latest WAL file. The store reaches back 6 to 7 days, so start the restore less than 6 days after the bad migration.

```yaml
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata:
  name: pixelfed-db-restore
  namespace: danielpetty-com-pixelfed
spec:
  instances: 1
  imageName: <the imageName of k8s/pixelfed/cluster.yaml>
  storage:
    storageClass: local-path-retain
    size: 10Gi
  bootstrap:
    recovery:
      source: pixelfed-db
      database: pixelfed
      owner: pixelfed
      recoveryTarget:
        targetTime: "<YYYY-MM-DD hh:mm:ss>+00"
  externalClusters:
    - name: pixelfed-db
      plugin:
        name: barman-cloud.cloudnative-pg.io
        parameters:
          barmanObjectName: pixelfed-db-store
          serverName: pixelfed-db
```

The new Cluster has no `plugins` entry, so it archives nothing into the store. Its pods carry the label `cnpg.io/cluster: pixelfed-db-restore`, so the egress policies of `pixelfed-db` do not match them: copy NetworkPolicies `pixelfed-db-api-egress` and `pixelfed-db-backup-egress` with that label in the `podSelector`, and copy the whole ingress policy of `pixelfed-db` with that label too. The namespace denies ingress by default, so without the rule for `cnpg-system` on port 8000 the operator cannot reach the instance and the Cluster never becomes healthy. Pixelfed pods need the same ingress rule if they connect to it. When the counts of `users`, `statuses` and `media` are right, either read the data from the new Cluster or move Pixelfed to it: point the database host of Pixelfed at Service `pixelfed-db-restore-rw` and the password at Secret `pixelfed-db-restore-app`. A Cluster that replaces `pixelfed-db` under the same name must archive to a new `serverName` in its `plugins` entry, because the archive refuses a path that already holds the backups of another server. Delete a drill Cluster after the check.

The restore needs the offline copy of `APP_KEY` (Secret `danielpetty-com-pixelfed.pixelfed-app-key`): Pixelfed cannot read the data that it encrypted with another key.

#### Restore the Media

K8up restores a snapshot into a claim with a `Restore` object. Make a scratch claim first, and restore into it. Never restore into `pixelfed-storage` while Pixelfed runs.

```yaml
apiVersion: k8up.io/v1
kind: Restore
metadata:
  name: pixelfed-storage-restore
  namespace: danielpetty-com-pixelfed
spec:
  snapshot: <ID from `kubectl -n danielpetty-com-pixelfed get snapshots.k8up.io`>
  podConfigRef:
    name: pixelfed-backup
  podSecurityContext:
    fsGroup: 33
  restoreMethod:
    folder:
      claimName: pixelfed-storage-scratch
  backend:
    repoPasswordSecretRef:
      name: backup-restic
      key: password
    s3:
      endpoint: http://seaweedfs-s3.object-store.svc.cluster.local:8333
      bucket: backups-danielpetty-com-pixelfed
      accessKeyIDSecretRef:
        name: object-store-backup
        key: accessKey
      secretAccessKeySecretRef:
        name: object-store-backup
        key: secretKey
```

Check the layout of the restored files, and compare the file count with the live count before you copy anything. The Job of the restore runs as user 33 through the `PodConfig`, so the files keep the owner `www-data`. The Restore sets `fsGroup: 33`, so user 33 can write into the new scratch claim.

---

#### Restore Tests

Three monthly CronJobs in the namespaces of their sources prove that each backup restores (`k8s/backup/restore-test/`). A Job that ends Failed keeps the last successful time of its CronJob, and the alert `BackupRestoreTestStale` of dan-petty/homelab fires 35 days after the last pass. The alert selects the CronJobs by the ending `-restore-test`, so the names are fixed.

| CronJob | Namespace | Source | Runs (UTC) | Known record |
| :--- | :--- | :--- | :--- | :--- |
| `k8up-restore-test` | `danielpetty-com` | `Schedule` `event-stream-backup` | Day 6, 20:30 | `/danielpetty-com-event-stream.db`: the integrity check says `ok`, and `activities` holds one or more rows |
| `k8up-restore-test` | `danielpetty-com-pixelfed` | `Schedule` `pixelfed-storage` | Day 1, 20:30 | The file `/data/pixelfed-storage/oauth-private.key` restores and is not empty |
| `pixelfed-db-restore-test` | `danielpetty-com-pixelfed` | `ObjectStore` `pixelfed-db-store`, which the test reads as `pixelfed-db-store-restore` | Day 9, 07:30 | One or more rows in `users` of database `pixelfed` |

- **Volume tests.** `restore-volume.py` restores the newest snapshot with `restic restore --verify` into an `emptyDir`, compares each restored file with `restic ls`, reads the largest file and checks the known record. It runs no `backup`, `forget`, `prune` or `unlock`, and it mounts no claim.
- **Read-only key.** Each test reads the store with Secret `object-store-restore` of its namespace. The key has only `s3:GetObject` and `s3:ListBucket` on the bucket of that namespace, so a test pod can delete no backup. The admin side makes the S3 identities and puts each key into the secret store (dan-petty/homelab), and the `ExternalSecret` objects of `k8s/backup/restore-test/secrets.yaml` read it. `make k8s-policy` fails when a test reads `object-store-backup`.
- **No lock.** A read-only key can write no restic lock, so the volume tests run restic with `--no-lock`, and a prune does not wait for them. The time keeps them apart: a test starts 14 h or more after the daily prune, and its latest start and longest run end before the next one. `make k8s-policy` checks both limits and the time zone. When the cluster is down for more than 7 h after 20:30, Kubernetes skips the run of that month: run the test by hand.
- **Database test.** `restore-database.py` creates the scratch Cluster `pixelfed-db-restore` with `bootstrap.recovery` and no WAL archiver, runs one `psql` query in a check pod, and deletes the check pod, the scratch Cluster and its claim. The scratch Cluster reads the backup through `ObjectStore` `pixelfed-db-store-restore`, which has the path of `pixelfed-db-store` and the read-only key, and it writes nothing there: `make k8s-policy` fails for a template with `isWALArchiver: true`.
- **API access.** The database test needs a Role and a RoleBinding for ServiceAccount `restore-test`. The AppProject of the tenant refuses both, so the admin side holds them (dan-petty/homelab, `k8s/backup/restore-test/`), and `make k8s-policy` fails when the render holds a `Role` or a `RoleBinding`. The volume tests call no API.
- **Parity.** `make k8s-policy` fails when a `Schedule` has no CronJob `k8up-restore-test`, when an `ObjectStore` other than the one of the scratch Cluster has no CronJob `<cluster>-restore-test`, or when a test CronJob is suspended.
- **Run one test by hand.** `kubectl -n <namespace> create job --from=cronjob/<name> <name>-manual`, then `kubectl -n <namespace> logs -f job/<name>-manual`. Delete the Job afterwards. Do not start a volume test between 04:00 and 06:00 UTC, when the prune runs.

## Front Page

The folder `site/` holds the front page: plain HTML, CSS and SVG, with one small script and no build step. The workflow `.github/workflows/pages.yml` publishes the folder at each push to `main` that changes it.

| File | Content |
| :--- | :--- |
| `index.html` | The page |
| `devsecops.html` | The page of the service "DevSecOps and compliance". The front page links it. |
| `kubernetes.html` | The page of the service "Kubernetes that costs less to run". The front page links it. |
| `gitlab.html` | The page of the service "CI/CD and developer platforms". The front page links it. |
| `404.html` | The page for an address that does not exist |
| `assets/design/` | The design base with its font files. Do not edit it. |
| `assets/site.css` | The styles that the design base does not give |
| `assets/live.js` | The script that fills the list of recent work |
| `og-image.png` | The preview image of a link to the page, 1200x630 |
| `favicon.svg`, `robots.txt`, `sitemap.xml` | The tab icon and the files for search engines |

To see the page on a workstation, run this command and open `http://127.0.0.1:8000/`:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory site
```

- **Facts**: [resume.yaml](https://github.com/dan-petty/resume/blob/main/resume.yaml) is the source of each job title, date and certification, and of the work that a service page describes. When it changes, change the pages also. No page names the present client.
- **Addresses**: Each link to a file of the site is relative, so the page works on the address of GitHub Pages and on the domain. The canonical link, the preview tags and the sitemap name `https://danielpetty.com/`.
- **Report a mistake**: The footer of `index.html` and of each service page has a link that opens an issue of this repository with the address of the page. When you copy a page, change the address in the link. The 404 page has no such link, because its address is the text that a visitor entered.
- **404 page**: GitHub Pages also shows it for an address with two or more levels, such as `/a/b`. Its relative links then find no style sheet, so the visitor sees plain text and the link to the domain.
- **Policy**: Each page has a Content-Security-Policy that permits only files of its own origin. The policy of `index.html` also permits one connection, to `https://api.danielpetty.com`. The page has no cookie and no tracking.
- **Recent work**: `assets/live.js` reads `https://api.danielpetty.com/feed.json` one time for each page load, with a time limit of 6 s. It shows the newest merged pull request or release of at most 6 repositories, with the date only. The type of an event comes from the tags of the item. Each text goes into the page as text, and only a link to `https://github.com/` gives a row.
- **When the feed does not answer**: The HTML holds a static sentence with a link to GitHub. The script replaces it only when the feed gives one valid row or more. If not, the sentence stays and an Info mark says that the live list is not available. The console of the browser shows the cause.
- **Design base**: `devops design export` of devops-cli writes the folder. The second command finds a file that differs from the installed version:

  ```bash
  devops design export --out site/assets/design
  devops design export --check --out site/assets/design
  ```

- **Copies of color values**: `favicon.svg` and the `theme-color` tags cannot read CSS variables, so they hold copies of `--color-accent` and `--color-bg`. When these tokens change, change the copies.
- **Preview image**: The image is a picture in the dark theme, with the styles and the line art of the page. When the picture changes, give the file a new name, because other sites keep the old picture.

`make test` checks the links, the policy, the preview tags and the styles of the pages (`services/event-stream/tests/test_front_page.py`). `make test-front-page` runs the script with good data and with each failure (`services/event-stream/tests/live.test.mjs`). It needs Node.

## Design Base of the Pages

The front page has its own copy of the design base (the section "Front Page"). This section is about the pages of the server.

The gallery page and the two pages of the event stream (the timeline and a note) have one look: the concept
"phosphor session" of the design base of [dan-petty/devops-cli](https://github.com/dan-petty/devops-cli)
(`docs/DESIGN.md`, "Phosphor layer"). The light form is a paper teletype printout. The dark form is a phosphor CRT.
The form follows the color setting of the visitor.

The base is six CSS files and the font files that `fonts.css` names in `fonts/`. The CSS files are `fonts.css`,
`tokens-base.css`, `tokens-light.css`, `tokens-dark.css`, `tokens-dark-explicit.css` and `phosphor.css`. A page loads
them in this order from its own origin, before its own style sheet. Each page set keeps a copy, and the two copies
are equal:

| Page set | Copy of the base | Own style sheet |
| :--- | :--- | :--- |
| Gallery | `k8s/pixelfed/gallery/site/` (in the ConfigMap `pixelfed-gallery-site`, and the font files in `pixelfed-gallery-fonts`) | `gallery.css` |
| Event stream | `services/event-stream/src/static/design/` (in the image) | `src/static/style.css` |

Do not edit these files. To update them, run the command of devops-cli for each copy:

```bash
for copy in k8s/pixelfed/gallery/site services/event-stream/src/static/design; do
  devops design export --out "$copy"
done
```

With the option `--check`, the command writes nothing and names each file that differs from the installed version.

The command does not delete a font file that the base no longer has, so delete it in each copy. The ConfigMap
`pixelfed-gallery-fonts` lists the font files in `k8s/pixelfed/gallery/kustomization.yaml`. When a font file comes or
goes, change that list also. `make test` fails when the list and the folder differ.

A page uses the components of the base by their `phosphor-` classes: the menu bar, the section rule, the screen
panel, the cards and the buttons. An own style sheet gives no rule to such a class. It reads each color, font,
length and time from a variable of the base, and it declares no variable. `make test` checks these rules
(`services/event-stream/tests/test_design_base.py`). The pages use the faces Source Sans 3 and Source Code Pro. The
font files hold the letters of the Western European languages, such as `é` and `ß`. For a different letter, such as
`ł` or `ő`, and when a face does not load, the text shows in the system faces that the font variables name after the
Source faces.

`services/event-stream/tests/test_pages_browser.py` opens the gallery, its viewer, the timeline and a note in
Chromium, with fixture data and no network. It uses the widths 400 px and 1280 px in the light and the dark theme.
A test fails on:

- a sideways scroll
- a text below a contrast of 4.5:1 on its ground
- a control that shows no change when it gets the keyboard focus
- an error of the page, or a request that no fixture answers

More tests in the file read the marks of the event stream, the text after a failed first load, and the report link.

`make test` skips these tests when Chromium is not installed. To install it with the system libraries that it needs,
run `uv run --directory services/event-stream playwright install --with-deps chromium` as a user that can
use `sudo`. CI uses the Google Chrome of the runner image, and a missing Chrome fails the job there.

Each `/static` address in a template of the event stream has the query `?v=<version>`, with one version for all
addresses. The service computes the version from the relative path and content of each file under
`services/event-stream/src/static` (`src/static_assets.py`), so a deploy that changes a static file changes each
link address with no hand-set number. Each successful response for a file under `/static/` sends
`Cache-Control: public, max-age=31536000, immutable`, so a browser keeps a versioned file for a year and gets a new
file at the new address. `fonts.css` names the font files with no version, so a browser can keep the earlier file of a
face for that time. The route `/gallery` sends `Cache-Control: private, no-cache`, so the gallery needs no such
version.

## Operational Runbook

| Action | Command |
|---|---|
| View live logs across all containers | `make logs` |
| View logs for a single service | `docker compose logs -f event-stream` |
| Restart all services | `make restart` |
| Run the tests of the event stream and the front page | `make test` |
| Run the tests of the script of the front page | `make test-front-page` |
| Run code linter | `make lint` |
| Check the render of `k8s/` against the Rego policies of `policy/` | `make k8s-policy` |
| Stop all containers | `make down` |

---

## CI Checks

The workflow `CI Quality Gate` (`.github/workflows/ci.yml`) runs for each pull request into `main`, each push to `main` and each manual run. The job `CI gate` gives one result for the workflow: it fails when a job of the workflow fails or is cancelled. The ruleset `main` requires it: the OpenTofu root `tf/github/dan-petty` of dan-petty/homelab holds this ruleset.

The K8s checks include `scripts/test-alerts.sh` and `make k8s-policy`. `make k8s-policy` unit-tests the Rego policies of `policy/` with `conftest verify`, and then checks `kustomize build k8s` as one input with `conftest test --combine`.

The job `Workflows` runs actionlint, shellcheck, zizmor and the validator of the Renovate config through the shared lint of dan-petty/github-workflows.

The workflow `Rerun transient` (`.github/workflows/rerun-transient.yml`) runs the failed jobs of a pull request again, one time, when the log of each failed job shows a temporary cause, such as a registry that did not answer. It leaves a failed test as it is ([rerun-transient.yml](https://github.com/dan-petty/github-workflows#rerun-transientyml)).

A push to `main` runs the workflow, K8s, Docker Compose and page script checks on the merged commit. A branch that is behind `main` can merge, so two pull requests can break `main` together, and the push run shows such a break. Argo CD synchronizes `k8s/` from `main` and does not wait for that run.

---

## Event Stream Image

The CI workflow builds the image `ghcr.io/dan-petty/danielpetty.com/event-stream` for `linux/amd64`. Trivy scans each build. The job stops on a CRITICAL vulnerability that has a fix, and on a secret in the image. A pull request, and a manual run on a branch other than `main`, build and scan the image with a token that cannot push it.

A push to `main` that changes `services/event-stream/` or `.github/workflows/ci.yml` publishes the image. A manual run on `main` also publishes it: on the **Actions** tab, select **CI Quality Gate** and then **Run workflow**. A push with no such change skips the publish and promote jobs.

Each publish run pushes the tag `sha-<short>`, the build of its commit. The job `promote-event-stream` then copies the newest `sha-<short>` image to the tag `main`. One promote runs at a time, so the tag `main` names the image of the newest commit that changes the service or `.github/workflows/ci.yml`. A newer push can cancel a promote that waits to run. That push run then shows a failed `CI gate`, and the tag `main` stays correct: the promote that runs reads the newest service commit of `main` again.

| Tag | Image |
|---|---|
| `main` | The newest build from `main` |
| `sha-<short>` | The build of the commit with this short SHA |

Each published image has a provenance attestation and an SBOM. To see the platform and the attestation manifest:

```bash
docker buildx imagetools inspect ghcr.io/dan-petty/danielpetty.com/event-stream:main
```

---

## Planned Public Addresses

`https://danielpetty.com/` is the address of the front page. GitHub Pages serves only the files of `site/`, so no route of the event stream answers there.

These parts of the server are not public:

- **Photo Feed**: planned at `https://pixelfed.danielpetty.com`, with the Pixelfed account `@dan@pixelfed.danielpetty.com` to follow.
- **ActivityPub Actor**: the actor has the name `@dan@danielpetty.com`, but no server answers for it. It is read-only, so you cannot follow it.
- **NodeInfo 2.0** (`/nodeinfo/2.0`) and **Live Event Stream** (`/api/stream/events`): only the private host of the event stream serves them.

The JSON Feed is the only part of the event stream with a public route: `https://api.danielpetty.com/feed.json`. The environment opens it: it permits the host for the namespace, sends the path through its public tunnel and holds the DNS record. No answer at that address means that one of the three is absent.

---

## License

This project is licensed under the [MIT License](LICENSE).

# Proposal

## Why

Issue #201: the Pixelfed database pod `pixelfed-db-1` crash-loops since a Renovate digest update moved the image from PostgreSQL 17.11 to PostgreSQL 18.6, and PostgreSQL 18 cannot open the PostgreSQL 17 data directory. Issue #202: the Argo CD application `danielpetty-com` stays Degraded, because a rolling update of `event-stream` cannot detach its `ReadWriteOnce` volume. Both fixes keep the application set healthy and edit manifests under `k8s/`, so one pull request delivers both.

## What Changes

- In `k8s/pixelfed/cluster.yaml`, set `imageName` to `ghcr.io/cloudnative-pg/postgresql:17.11@sha256:70664ebc...`, the image that wrote the data. The tag and the digest name the same version.
- In `.github/renovate.json`, disable the major updates of `ghcr.io/cloudnative-pg/postgresql`. A major upgrade is a planned change with a backup first (#34).
- In `k8s/event-stream/deployment.yaml`, set `strategy.type` to `Recreate` and remove `rollingUpdate`.
- The change has no spec delta: it changes manifests and a Renovate setting, and the validators named in the tasks prove them. Set `skip_specs: true`.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Manifests: `k8s/pixelfed/cluster.yaml`, `k8s/event-stream/deployment.yaml`
- Config: `.github/renovate.json`

## Feasibility

- Premise confirmed on the live cluster on 2026-12-04: `kubectl logs pixelfed-db-1 --previous` shows `FATAL: database files are incompatible with server`. `pg_controldata` shows `pg_control version number: 1700` and `Catalog version number: 202406281` (PostgreSQL 17), and `Database cluster state: shut down`.
- `skopeo inspect --config` of `sha256:70664ebc...` gives `org.opencontainers.image.version: 17.11`. The same command for `sha256:899d3ed5...` gives `18.6`.
- `README.md` and `ARCHITECTURE.md` state PostgreSQL 17, and the Compose stack uses `postgres:17-alpine`. The pin therefore returns to the documented major.
- For #202: `kubectl get pods -o wide` shows the old pod and the new pod on two nodes, and the event `FailedAttachVolume ... Volume is already used by pod(s)` on the new pod. The claim `event-stream-data` is `ReadWriteOnce`. `maxUnavailable: 0` blocks the stop of the old pod.
- No backup of `pixelfed-db` exists (`kubectl get backup,scheduledbackup` returns none), so the change does no data repair and no major upgrade.

## Existing Tool Considered

CloudNativePG covers the major upgrade (declarative in-place upgrade by a change of `imageName`) and Renovate covers the hold of major updates with `matchUpdateTypes`. The change builds no own code and deletes no internal code.

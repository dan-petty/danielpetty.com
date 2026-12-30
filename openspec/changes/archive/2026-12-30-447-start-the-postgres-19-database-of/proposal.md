# Proposal: #447

## Why

`make up` cannot start the database of the local Compose stack (#447). `docker-compose.yml` runs `postgres:19-alpine` but mounts `postgres_data` at `/var/lib/postgresql/data`, the pre-18 data path, so the container exits with status 1 and `pixelfed-app` never becomes healthy. The CI job `validate-docker-compose` checks the file and pulls images without starting a container, so no check catches this failure before merge.

## What Changes

- `docker-compose.yml`: mount `postgres_data` at `/var/lib/postgresql` on `pixelfed-db`, as PostgreSQL 18 and later images require, and correct the service comment from PostgreSQL 17 to PostgreSQL 19.
- `.github/workflows/ci.yml`: in `validate-docker-compose`, start `pixelfed-db`, `pixelfed-redis` and `event-stream` with `docker compose up --wait`, so a later major PostgreSQL image that cannot start fails the pull request.
- `README.md`: name PostgreSQL 19 in the overview and architecture diagram, and add steps that dump an existing local `postgres_data` volume with the old PostgreSQL image and load the dump into PostgreSQL 19.
- `ARCHITECTURE.md`: name PostgreSQL 19 and the image `postgres:19-alpine` for the Compose stack in the two places that name PostgreSQL 17, and remove the claim that this major matches the hosted cluster, which runs PostgreSQL 18.
- Spec delta: a new capability `compose-stack` states the data mount, the version text, the CI startup check and the documented local volume upgrade.

The change fits one pull request.

## Capabilities

### New Capabilities

- `compose-stack`: the local Docker Compose development stack: its PostgreSQL data mount and version text, the CI startup check of the database, cache and event stream services, and the documented upgrade of an old local database volume.

### Modified Capabilities

None.

## Impact

- `docker-compose.yml`
- `.github/workflows/ci.yml`
- `README.md`
- `ARCHITECTURE.md`
- `openspec/specs/compose-stack/spec.md`

No application code changes. The hosted Kubernetes deployment is not affected: it runs PostgreSQL 18 through CloudNativePG and does not use `docker-compose.yml`.

## Feasibility

**Premise verdict:** holds

- Checked in this checkout at `92d5e12` on 2026-12-30: `docker-compose.yml:119` runs `postgres:19-alpine@sha256:89b4108c...`, `docker-compose.yml:127` mounts `postgres_data:/var/lib/postgresql/data`, and the comment above the service still says PostgreSQL 17.
- The issue reproduced the failure on 2026-12-30 with `postgres:19-alpine` and an empty volume at `/var/lib/postgresql/data`: the container exits 1 and prints `there appears to be PostgreSQL data in: /var/lib/postgresql/data (unused mount/volume)`. The official PostgreSQL image documentation states that from version 18 `PGDATA` is `/var/lib/postgresql/<version>/docker`, so the volume mounts at `/var/lib/postgresql`.
- `.github/workflows/ci.yml` `validate-docker-compose` runs only `docker compose config --quiet`, `docker compose build event-stream`, `docker compose pull --ignore-buildable` and `make test-gallery-tiler`; it starts no service.
- `README.md:26` and `README.md:46` name PostgreSQL 17 for Pixelfed. With the database image at major 19, the change updates those references and adds the local volume migration steps.
- Docker is not installed in the planning checkout, so no compose container was started here; the implementation proves the mount with `docker compose config` and the startup with the CI job.

## Existing Tool Considered

Docker Compose provides `docker compose up --wait`, which waits on the `healthcheck` entries that `docker-compose.yml` already defines for `pixelfed-db`, `pixelfed-redis` and `event-stream`. The change adds no tool, no code and deletes no internal code.

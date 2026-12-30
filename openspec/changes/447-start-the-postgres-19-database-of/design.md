# Design

## Context

See proposal.md - Why. The Compose stack defines health checks for `event-stream`, `pixelfed-db` and `pixelfed-redis`, so `docker compose up --wait` can wait on them without new probes. The local deployment is independent of the CloudNativePG cluster in `k8s/pixelfed`.

## Decisions

- **Mount `postgres_data` at `/var/lib/postgresql`.** The official PostgreSQL image from version 18 sets `PGDATA` to `/var/lib/postgresql/<version>/docker` and stops when it finds a mount at `/var/lib/postgresql/data`. Mounting the parent directory lets the image create the versioned directory inside the named volume, and the same mount works for the next major version without another path change.
- **Keep the existing named volume `postgres_data`.** Renaming the volume would leave existing local data behind and lose the name that users already have. An old volume holds its data at the volume root, and the new image does not start with it: it finds `/var/lib/postgresql/PG_VERSION`, prints `there appears to be PostgreSQL data in: /var/lib/postgresql` and exits with status 1 (tested on 2026-12-30 with the pinned image). So the README steps remove the old volume after the dump and before the first start of PostgreSQL 19.
- **Start the three services in `validate-docker-compose` with `docker compose up --wait`.** The job already builds `event-stream` and pulls the other images after copying both example env files. Starting `pixelfed-db`, `pixelfed-redis` and `event-stream` exercises the health checks and fails the job when a major image refuses its mount. `pixelfed-app` is excluded because it waits on the database and its first start runs migrations, which the existing `test-gallery-tiler` step does not need.
- **Document the local volume upgrade with `pg_dump` and `psql`.** A user with a pre-existing `postgres_data` volume starts the old image (`postgres:17-alpine`) against the old mount path to dump the database with `pg_dump`, checks that the dump is complete, removes the old volume, starts only `pixelfed-db` with an empty volume, and loads the dump into PostgreSQL 19 with `psql` before `pixelfed-app` starts and runs its migrations. The commands use the volume name printed by `docker volume ls` and the credentials from `.env`, so no secret is written into the document.

## Rejected alternatives

- Mount at `/var/lib/postgresql/19/docker`: rejected. It hard-codes the major version, so every future major image update breaks the mount again, which is the failure this change removes.
- Set `PGDATA=/var/lib/postgresql/data` to keep the old mount: rejected. PostgreSQL 18 and later official images treat a mount at `/var/lib/postgresql/data` as unused and stop before running the server, as the issue reproduction shows.
- Keep the CI job at `docker compose config` and pull only: rejected. Both pass while `pixelfed-db` fails to start, which is why this defect reached the branch unnoticed.
- Add a new CI tool or custom script: rejected. The existing health checks and `docker compose up --wait` cover the check with no new code.

## Risks / Trade-offs

- A local volume that held PostgreSQL 17 data does not boot on 19 without the documented dump and load → the README section gives the exact steps in their order, and it removes the volume only after a check of the dump, and the CI empty-volume startup still proves the mount path.
- The CI job now pulls and starts three containers, adding a few seconds to `validate-docker-compose` → the job already pulls those images, and `--wait` is bounded by the health check intervals and retries in `docker-compose.yml`.

## Open Questions

None.

# Design

## Context

See the proposal's Why. `make up` starts `pixelfed-app` only when `pixelfed-db` and `pixelfed-redis` are healthy.

## Goals / Non-Goals

Goals: the same dev container on each computer until a commit changes it.

Non-Goals: a different container engine.

## Decisions

1. **Keep Docker.**
   - Rejected: `devtools/base` with the Feature `podman-in-podman` 1.1.0. Podman starts health checks with a systemd
     timer, and the dev container has no systemd. A service with `condition: service_healthy` did not start in 60 s, and
     `docker compose up -d` did not end.
   - Rejected: `devtools/base` with `docker-in-docker` 4.1.4. The image is on Debian sid, and the Feature supports Debian
     up to version 13.
2. **Write exact Feature versions.** Renovate updates an exact version and the lock file in one pull request.
   - Rejected: a major version with the lock file. No pull request then shows an update.

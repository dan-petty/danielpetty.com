# Proposal: #470

## Why

`make test` and `make lint` start `uv`, and the dev container does not have it (#470).

## What Changes

- The image of the dev container is `ghcr.io/dan-petty/devtools/fullstack`, at a tag and its digest. It has Python 3.15,
  uv, Node.js and the GitHub CLI, so the Feature `github-cli` goes away.
- The Feature `podman-in-podman` replaces `docker-in-docker`, with the option `dockerCompat`. `docker-in-docker` has no
  support for Debian sid, the release of the image. The commands of the `Makefile` stay as they are.
- `README.md` names the dev container, the programs that it does not have, and the later start of the health checks.
- No spec delta: the services and the website do not change.
- Fits in one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Code: `.devcontainer/devcontainer.json`, `.devcontainer/devcontainer-lock.json` and `README.md`.
- Data: the new dev container has an empty container storage. The volumes of a local stack in the storage of
  `docker-in-docker` do not move.

## Feasibility

Tested on 2027-01-01 on linux/amd64, in the new dev container:

- `make up` starts the six containers of the stack. The five services with a health check become healthy, and
  `pixelfed-app` waits for the database and the cache (`condition: service_healthy`).
- The event stream answers `/healthz` with 200, and Pixelfed answers its home page with 200.
- `make test`, `make lint`, `make test-front-page`, `make test-gallery-page` and `make test-gallery-tiler` pass.
  `make test` skips its 55 browser tests, because the container has no Chromium (`README.md` names the command that
  installs it).
- The Feature runs health checks since version 1.2.0 (dan-petty/devcontainer-features#190), on linux/amd64 only. On
  arm64, a container with a health check stays `starting`.

## Existing Tool Considered

The image and the Feature exist. A `Dockerfile` that copies `uv` from `ghcr.io/astral-sh/uv` also gives `uv`, but it adds
a file and a third version to keep up to date. The change builds no tool and deletes no internal code.

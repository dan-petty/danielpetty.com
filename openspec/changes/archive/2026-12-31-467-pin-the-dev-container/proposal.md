# Proposal: #467

## Why

The dev container is on Debian 12, its two Features have no exact version, and it has no lock file (#467). Two persons
who create it on different days can get different contents, and no commit shows the change.

## What Changes

- The image is the Debian 13 variant of the same image, `3-3.15-trixie`, at its digest.
- The Features `docker-in-docker` and `github-cli` have their exact versions, and `devcontainer-lock.json` holds their
  digests.
- The option `moby` is `false`, because the Moby packages do not exist for Debian 13. The Feature then installs Docker
  CE. The option `enableMoby` goes away, because the Feature has no option of that name.
- No spec delta: the services and the website do not change.
- Fits in one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Code: `.devcontainer/devcontainer.json` and `.devcontainer/devcontainer-lock.json`.
- Order: the lock file task of Renovate must cover this repository first (dan-petty/homelab#2658). Before that, an
  update leaves the lock file at the old version.

## Feasibility

Tested on 2026-12-31 on linux/amd64. The host is a rootless Podman container.

- The dev container builds and starts. It has Docker 29.10.2, Compose v5.8.1, the GitHub CLI 2.108.0 and Python 3.15.2,
  the same versions as the container on Debian 12.
- `docker compose config` passes, and Docker pulls the images of the services.
- Not shown: that the services start. This host does not let the inner Docker make a control group
  (`mkdir /sys/fs/cgroup/docker: permission denied`). The unchanged container on Debian 12 stops with the same error on
  this host, so the change is not the cause.
- The CI job `validate-docker-compose` starts the database, the cache and the event stream with Docker on a usual
  runner, but not in the dev container.

## Existing Tool Considered

The lock file is a function of the Dev Containers CLI. The change builds no tool and deletes no internal code.

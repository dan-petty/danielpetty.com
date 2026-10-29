# Proposal

## Why

The event-stream Docker image fails to build because uv venv does not activate the environment, so uv pip install cannot find a virtual environment. Even if it built, it would ignore uv.lock and use an unpinned uv image. CI tests on Python 3.12 while the image targets 3.13. CI never builds the image and does not enforce the lock file. See #6.

## What Changes

- Rewrite services/event-stream/Dockerfile to use uv sync --locked --no-install-project with a pinned ghcr.io/astral-sh/uv:0.12.16 image
- Add services/event-stream/.python-version containing 3.13
- Update .github/workflows/ci.yml to use uv run --locked, add docker compose build event-stream and docker compose pull --ignore-buildable, and remove the uv python install 3.12 step
- The change fits one pull request.

## Capabilities

### New Capabilities

- `event-stream-build`: docker-image-uses-locked-deps, ci-enforces-locked-resolution, ci-builds-event-stream-image, python-version-pinned-to-3-13

### Modified Capabilities

None.

## Impact

None.

## Feasibility

- The premise is confirmed by the inputs. services/event-stream/Dockerfile line 5 shows COPY --from=ghcr.io/astral-sh/uv:latest. Line 22 shows ENV PATH=/opt/venv/bin:$PATH. The ci.yml context shows uv python install 3.12. ARCHITECTURE.md states Python 3.13.
- The fix is a rewrite of the Dockerfile, a new .python-version file, and edits to ci.yml. No new library or service is needed.
- First check: run docker compose build event-stream to confirm the image builds after the rewrite.
- Second check: run uv run --locked in services/event-stream/ to confirm the lock file resolves.
- Third check: run docker compose up -d event-stream, then curl -f http://localhost:8000/healthz to confirm the container answers.

## Existing Tool Considered

uv (the Python package manager by Astral) covers dependency resolution, lock-file enforcement, and virtual-environment management. The change fixes how the existing Dockerfile and CI invoke uv. No custom code is built to replace uv. The internal code deleted is the uv venv /opt/venv && uv pip install --no-cache -r pyproject.toml sequence in services/event-stream/Dockerfile lines 8-9.

# Design

## Decisions

- **Pin the uv image to ghcr.io/astral-sh/uv:0.12.16**: The reporter reproduced the failure with uv 0.12.16. A pinned tag makes builds reproducible and prevents silent changes from upstream uv releases.
- **Use uv sync --locked --no-install-project instead of uv venv && uv pip install**: uv venv does not activate the environment, so uv pip install fails. uv sync --locked reads uv.lock and installs the exact locked versions. This follows uv's Docker guide.
- **Add services/event-stream/.python-version containing 3.13**: The image uses python:3.13-slim and ARCHITECTURE.md states Python 3.13. A .python-version file pins uv and CI to that version and removes the need for a uv python install step.
- **Add docker compose build event-stream and docker compose pull --ignore-buildable to the CI compose job**: docker compose config --quiet only validates YAML syntax. Building the image and pulling referenced tags catches build failures and missing image tags in CI.
- **Use uv run --locked in CI**: Without --locked, a stale uv.lock is silently re-resolved. With --locked, a stale or missing lock file causes a hard failure.

## Rejected alternatives

- **Keep ghcr.io/astral-sh/uv:latest in the Dockerfile**: Dockerfile line 5 shows COPY --from=ghcr.io/astral-sh/uv:latest. Each build can pull a different uv version that CI never tested.
- **Keep uv venv /opt/venv && uv pip install --no-cache -r pyproject.toml**: uv venv does not activate the environment. VIRTUAL_ENV is unset. uv pip install stops with 'No virtual environment found'. The step also resolves fresh from pyproject.toml ranges and ignores uv.lock.
- **Keep only docker compose config --quiet in the CI compose job**: ci.yml lines 44-45 show only docker compose config --quiet. This validates YAML syntax but never builds the image or resolves image tags. The build failure and missing Pixelfed tag passed all three CI runs.
- **Keep uv run without --locked in CI**: ci.yml lines 29 and 32 show uv run without --locked. A stale lock is silently re-resolved instead of failing.
- **Keep uv python install 3.12 in CI**: ci.yml shows uv python install 3.12. The image targets python:3.13-slim and ARCHITECTURE.md states Python 3.13. Testing on 3.12 does not match the runtime.

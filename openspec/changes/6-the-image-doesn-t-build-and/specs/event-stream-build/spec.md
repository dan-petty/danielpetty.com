## Purpose
Defines how the event-stream Docker image is built with locked dependencies, which Python version it targets, and how CI validates the build and enforces the lock file.

## ADDED Requirements

### Requirement: docker-image-uses-locked-deps
The event-stream Dockerfile SHALL install dependencies using `uv sync --locked --no-install-project` from a pinned `ghcr.io/astral-sh/uv` image.

#### Scenario: pinned-uv-image
- **WHEN** the Dockerfile text is read
- **THEN** it contains a specific version tag of ghcr.io/astral-sh/uv and does not contain the latest tag

#### Scenario: locked-sync-command
- **WHEN** the Dockerfile text is read
- **THEN** it contains uv sync --locked --no-install-project and does not contain uv venv or uv pip install

### Requirement: ci-enforces-locked-resolution
CI SHALL invoke `uv run --locked` so that a stale or missing `uv.lock` causes a hard failure.

#### Scenario: locked-flag-present
- **WHEN** the CI workflow YAML text is read
- **THEN** every uv run invocation includes the --locked flag

### Requirement: ci-builds-event-stream-image
CI SHALL run `docker compose build event-stream` and `docker compose pull --ignore-buildable` in the compose job.

#### Scenario: compose-build-and-pull
- **WHEN** the CI workflow YAML text is read
- **THEN** the compose job contains docker compose build event-stream and docker compose pull --ignore-buildable

### Requirement: python-version-pinned-to-3-13
The event-stream service SHALL target Python 3.13, and CI SHALL test on that version without a separate `uv python install` step.

#### Scenario: python-version-file-content
- **WHEN** services/event-stream/.python-version is read
- **THEN** its stripped content equals 3.13

#### Scenario: no-312-install-step
- **WHEN** the CI workflow YAML text is read
- **THEN** it does not contain a uv python install 3.12 step

# Tasks

## 1. Rewrite the event-stream Dockerfile and add .python-version

Reads: None.. Changes: None..

- [ ] 1.1 Write tests/test_dockerfile.py. It reads services/event-stream/Dockerfile as text. Assert the text contains 'ghcr.io/astral-sh/uv:0.12.16'. Assert it contains 'uv sync --locked --no-install-project'. Assert it does not contain 'uv venv'. Assert it does not contain 'uv pip install'. Assert it contains 'python:3.13-slim'. Assert services/event-stream/.python-version exists and its stripped content equals '3.13'., and verify that `uv run devops ci test tests/test_dockerfile.py` fails on the base
- [ ] 1.2 Rewrite services/event-stream/Dockerfile. Use python:3.13-slim as the base image. COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /bin/uv. Set WORKDIR /app. COPY pyproject.toml uv.lock ./. RUN uv sync --locked --no-install-project. COPY src/ ./src/. Create appuser with useradd -u 1001 -g appgroup -s /bin/sh appuser. Set ENV PATH=/app/.venv/bin:$PATH. Set the CMD to run the uvicorn server on port 8000. Create services/event-stream/.python-version with the single line 3.13., and verify that `uv run devops ci test tests/test_dockerfile.py` passes
- [ ] 1.3 None., run `uv run devops docs generate --sync-readme`, and verify that `uv run devops ci docs` passes

## 2. Update the CI workflow for event-stream

Reads: None.. Changes: None..

- [ ] 2.1 Write tests/test_ci_workflow.py. It reads .github/workflows/ci.yml as text. Assert the text contains 'uv run --locked'. Assert it does not contain 'uv python install 3.12'. Assert it contains 'docker compose build event-stream'. Assert it contains 'docker compose pull --ignore-buildable'., and verify that `uv run devops ci test tests/test_ci_workflow.py` fails on the base
- [ ] 2.2 Edit .github/workflows/ci.yml. Remove the uv python install 3.12 step. Change every uv run invocation to uv run --locked. In the compose job, replace docker compose config --quiet with docker compose build event-stream. Add docker compose pull --ignore-buildable after the build step., and verify that `uv run devops ci test tests/test_ci_workflow.py` passes
- [ ] 2.3 None., run `uv run devops docs generate --sync-readme`, and verify that `uv run devops ci docs` passes

## Workflow follow-up

- Pending a person: review the diff in tuicr (tuicr -r <base>..HEAD).

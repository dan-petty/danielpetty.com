# Build stage: install the dependencies from uv.lock with a pinned uv.
# This follows https://docs.astral.sh/uv/guides/integration/docker/
FROM python:3.15-slim@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.11@sha256:1ea230654c80de5037be1cee4885211349a1cbae3606d4d69c9bd975783759e1 /uv /bin/uv

# Compile bytecode at build time. Copy packages out of the cache mount,
# because the cache is on a different file system. Use the Python of this
# image, which is the same interpreter as in the runtime stage.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# --locked stops the build when uv.lock does not agree with pyproject.toml.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project

# Final runtime image
FROM python:3.15-slim@sha256:08a4c22c92b79ec821a7ad49768480039ee5b7accac3955228e75366e30abc8e AS runner

WORKDIR /app

RUN groupadd -g 1001 appgroup && \
    useradd -u 1001 -g appgroup -s /bin/sh appuser && \
    mkdir -p /data && \
    chown -R appuser:appgroup /data

# Keep the build path: the scripts in .venv/bin start /app/.venv/bin/python.
COPY --from=builder /app/.venv /app/.venv
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    EVENT_DB_PATH=/data/events.db

COPY src/ ./src/

USER appuser

# 8000 is the app port. 9090 is the Prometheus metrics port, which no proxy routes.
EXPOSE 8000 9090

# On SIGTERM, uvicorn waits at most 20 s for open requests, then cancels them
# and runs the lifespan shutdown. The pod grace period is 30 s, so this ends
# first. The access log is off because each line holds the client address.
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--timeout-graceful-shutdown", "20", "--no-access-log"]

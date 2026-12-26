# Build stage: install the dependencies from uv.lock with a pinned uv.
# This follows https://docs.astral.sh/uv/guides/integration/docker/
FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a AS builder

COPY --from=ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f /uv /bin/uv

# Compile bytecode at build time. Copy packages out of the cache mount,
# because the cache is on a different file system. Use the Python of this
# image, which is the same interpreter as in the runtime stage.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

WORKDIR /app

# --locked stops the build when uv.lock does not agree with pyproject.toml.
# --no-dev leaves out the development tools, which uv installs by default.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

# Final runtime image
# httpx2 checks TLS with the CA certificates of this image.
FROM python:3.15-slim@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a AS runner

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

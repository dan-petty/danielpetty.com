# Build stage: install the dependencies from uv.lock with a pinned uv.
# This follows https://docs.astral.sh/uv/guides/integration/docker/
FROM python:3.15-slim@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.14@sha256:c27ad011934a5ce853963fef628d402706dac38f6621bf9ccdae416e8fb225e8 /uv /bin/uv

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
FROM python:3.15-slim@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d AS runner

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

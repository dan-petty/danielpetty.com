# Proposal: set up Python in the event stream as devops-cli does

## Why

The commands of the service README start the wrong tools (#392). The development tools are in an extra, and `uv run` installs an extra only when a flag names it. `uv run pytest` then starts the `pytest` of the machine and not the one of `uv.lock`. No check showed this, because the commands of CI name the extra.

The service also uses `httpx`, and devops-cli uses `httpx2`, the fork that Pydantic maintains. The test client of Starlette prints a deprecation for `httpx`.

## What Changes

- The development tools are in the dependency group `dev`, which `uv run` installs by default. `ci.yml` and the `Makefile` name no extra, so CI runs the commands of the README, with `--locked`.
- `httpx2` replaces `httpx` in the service and in its tests. It reads server-sent events itself, so `httpx-sse` goes.
- The image build gets `--no-dev`, which keeps the development tools out of the image.
- `ARCHITECTURE.md` names the client, and the service README names the group.

No route, setting or metric of the service changes, so no spec changes. The change fits one pull request.

## Impact

- `services/event-stream/`, `.github/workflows/ci.yml`, `Makefile`, `ARCHITECTURE.md`
- A command with `--extra dev` stops with an error. Issue #355 and its open pull request #388 name such commands.
- The service still has 31 packages in the image. `httpx2` 2.18.2, `httpcore2` 2.18.2 and `truststore` 0.10.5 replace `httpx` 0.29.0, `httpcore` 1.0.9 and `certifi` 2026.11.20. No other version moves.
- The CA certificates come from the base image and no longer from `certifi`. The image still trusts 45 authorities that `certifi` removed. `design.md` compares both lists.
- `httpx2` had 12 releases in the last 90 days, and `httpx` had 1. Renovate merges each one after the checks, which publishes a new image and restarts the one pod.
- A feed whose gzip data is cut gives no item and one error in the log. With `httpx` it gave the items before the cut.

## Feasibility

- The commands ran in a clean copy with an empty home folder, on a machine with its own `pytest` 9.1.1 and `ruff` 0.16.9. Before, `uv run` started these two. Now it starts 9.2.0 and 0.17.8, the versions of `uv.lock`. All 162 tests pass with no warning.
- On a machine with no `pytest`, the old form stops with `Failed to spawn: pytest`. The README of the GitHub runner image lists no `pytest`, so CI fails when the tools leave the group.
- The image was built with this `Dockerfile` and ran with the limits of the deployment: uid 1001, a read-only root and 256 MB. Each route answered as before. Trivy found no secret in it and no critical vulnerability with a fix. The build took uv 0.14.0 from PyPI, because the test machine cannot load an image from ghcr.io.
- Renovate 45.51.0 finds the four tools in the group with their locked versions.
- Not run: the workflow on GitHub, the cluster, and a successful harvest from the real GitHub API.

## Existing Tool Considered

Dependency groups are a Python standard (PEP 735) that uv supports. `httpx2` is open (BSD-3-Clause) and maintained. The change builds nothing. It deletes the dependency `httpx-sse` and no internal code.

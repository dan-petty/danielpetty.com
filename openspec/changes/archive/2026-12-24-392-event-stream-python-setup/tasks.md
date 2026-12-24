# Tasks

## 1. The dependency group and the client

Kind: refactor that keeps behavior. Changes: `services/event-stream/pyproject.toml`, `services/event-stream/uv.lock`, `services/event-stream/src/harvester.py`, nine files of `services/event-stream/tests/`.

- [x] 1.1 The development tools are in the group `dev`, and `uv run` starts the versions of `uv.lock`
  - Verification: `$ uv run --directory services/event-stream pytest --version` and `$ uv run --directory services/event-stream ruff --version` print the versions of `uv.lock`
- [x] 1.2 The harvester and the tests use `httpx2`, and the tests read the events of the stream with `client.sse()`
  - Verification: `$ uv run --directory services/event-stream --locked pytest`
- [x] 1.3 No file of the service names `httpx` or `httpx-sse`
  - Verification: `$ git grep -n -w -E 'httpx|httpx.sse|certifi' -- services` prints nothing

## 2. The commands and the image

Kind: workflows and manifests. Changes: `.github/workflows/ci.yml`, `Makefile`, `services/event-stream/Dockerfile`.

- [x] 2.1 The commands of CI and of the `Makefile` name no extra
  - Verification: `$ make test lint`
- [x] 2.2 The image holds none of the development tools
  - Verification: `$ docker build -t event-stream services/event-stream`, then `$ docker run --rm event-stream python -c "import importlib.util as u; print(u.find_spec('httpx2') is not None, u.find_spec('pytest'))"` prints `True None`

## 3. The documents

Kind: documents. Changes: `ARCHITECTURE.md`, `services/event-stream/README.md`.

- [x] 3.1 `ARCHITECTURE.md` names the client `httpx2`, and the service README names the group `dev`
  - Verification: `$ git grep -n -E 'httpx2|group .dev' -- ARCHITECTURE.md services/event-stream/README.md` prints two lines

## Workflow follow-up

- Pending a person: the merge of the pull request, because only a person merges a pull request outside homelab.

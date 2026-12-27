# Tasks

## 1. Real titles

Kind: code. Changes: `services/event-stream/src/harvester.py`, `services/event-stream/src/db.py`, `services/event-stream/README.md`.

- [x] 1.1 Set the title from one search, and keep a stored title without it
  - Verification: `$ uv run --directory services/event-stream pytest tests/test_pull_request_titles.py`
- [x] 1.2 Describe the title in the README and in the specification
  - Verification: `$ openspec validate --specs --strict`

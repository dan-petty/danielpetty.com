# Tasks

## 1. Remove the trailing space and guard the stylesheet

Kind: other. Reads: `services/event-stream/src/static/style.css`, `.pre-commit-config.yaml`, `services/event-stream/tests/test_security_headers.py`. Changes: `services/event-stream/src/static/style.css`, `services/event-stream/tests/test_static_assets.py` (new).

- [ ] 1.1 Write `services/event-stream/tests/test_static_assets.py` first. It resolves `services/event-stream/src/static/style.css` from `Path(__file__).resolve().parents[1]`, reads the file as UTF-8, splits it into lines, and asserts that no line differs from its `rstrip()` value. Run `uv run devops ci test services/event-stream/tests/test_static_assets.py` and see it fail on line 27. Remove the one space after `background-image:` on line 27 of `services/event-stream/src/static/style.css`. Keep the two `radial-gradient` values on lines 28 and 29 and change no other line. Run the command again and see it pass. Run `pre-commit run --all-files` and see the hook pass with no file changed
  - Verification: `$ uv run devops ci test services/event-stream/tests/test_static_assets.py` passes

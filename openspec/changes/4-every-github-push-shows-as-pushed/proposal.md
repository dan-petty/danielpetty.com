# Proposal

## Why

Issue #4 reports that every GitHub push shows 'Pushed 0 commits' because the harvester reads a `commits` field the public Events API no longer sends, and that pull requests are never harvested because `_parse_github_event` only handles PushEvent and ReleaseEvent. Tests pass because their fixtures mirror the old payload shape.

## What Changes

- Rewrite `_parse_github_push` to build the title from `ref` and `head` only, removing the `commits` dependency.
- Add `_parse_github_pull_request` to map PullRequestEvent with action `opened` or `merged` to an activity item.
- Update `_parse_github_event` to dispatch PullRequestEvent to the new handler.
- Update test fixtures to the current API payload shape (no `commits` key).
- Add tests for PushEvent without commits, PullRequestEvent opened, merged, and labeled.
- List PullRequestEvent in README.md, ARCHITECTURE.md, and services/event-stream/README.md.
- The change fits one pull request.

## Capabilities

### New Capabilities

- `github-event-harvesting`: push-event-title-without-commits, pull-request-event-harvesting, pull-request-action-filtering

### Modified Capabilities

None.

## Impact

None.

## Feasibility

- Confirmed: `services/event-stream/src/harvester.py:20-26` calls `payload.get("commits", [])` which defaults to an empty list, producing a count of 0 for every push.
- Confirmed: `services/event-stream/tests/test_store_and_harvester.py:48-55` includes a `"commits"` key in the fixture, masking the bug.
- Confirmed: `services/event-stream/src/harvester.py:45-57` (`_parse_github_event`) only branches on PushEvent and ReleaseEvent; PullRequestEvent falls through and is dropped.
- Confirmed: `README.md:13` mentions pull requests, `ARCHITECTURE.md:84` lists only PushEvent and ReleaseEvent, and `services/event-stream/README.md` Features section omits pull requests.
- First implementation check: run `uv run pytest services/event-stream/tests/test_store_and_harvester.py -v` to confirm existing tests pass before changes.
- Second implementation check: after updating fixtures, run the same command to confirm the new push and PR tests pass.

## Existing Tool Considered

No external library maps GitHub Events API payloads to activity items. The change rewrites the internal `_parse_github_push` function in `services/event-stream/src/harvester.py` (lines 20-26) and adds a `_parse_github_pull_request` function. The old commit-count logic is replaced. Estimated cost: about 200 tokens to build, about 50 tokens per fix cycle, under 5 minutes elapsed.

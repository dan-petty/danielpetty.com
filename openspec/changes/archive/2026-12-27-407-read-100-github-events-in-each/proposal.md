# Proposal: read 100 GitHub events in each harvest

## Why

The harvester asks GitHub for the public events of the user once for each harvest, with the default page size of 30 (#407). Between two harvests of 5 minutes more than 30 events can occur, and when they do, a merge or a release of that window reaches neither the store nor `/feed.json`, and nothing shows the loss.

## What Changes

- The one GitHub events request of a harvest sets the query parameter `per_page=100`, the largest page of the GitHub REST API for that endpoint. The number of requests of a harvest stays one.
- The harvest stores each event of the answer that maps to an item, so a merged pull request or a release at position 60 of the answer is stored with the tag `pr-merged` or `release`.
- The README of the service says the page size of the request.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `public-feed`: two added requirements. The harvester reads 100 GitHub events in one request with `per_page=100`, and a merge inside the first 100 events of the answer reaches the store.

## Impact

- Code: `services/event-stream/src/harvester.py`
- Tests: `services/event-stream/tests/test_store_and_harvester.py`
- Documents: `services/event-stream/README.md`
- Dependencies: none
- Deleted: no code. The loop over the answer of `harvest_github` already stores each event that maps to an item.
- Each harvest parses up to 100 events instead of 30 from one request, so the body is about three times larger and the number of requests against the GitHub rate limit does not change.
- No setting, no store migration and no manifest changes.

## Feasibility

**Premise verdict:** holds

- `harvest_github` in `services/event-stream/src/harvester.py` sends `client.get(url, headers=headers)` with `url = f"https://api.github.com/users/{self.github_username}/events/public"` and no query parameter, so GitHub applies its default page size of 30, as the issue states.
- The installed client is httpx2 2.18.2 (`services/event-stream/uv.lock`, checked with `uv run --directory services/event-stream python -c "import httpx2, inspect; print(httpx2.__version__, inspect.signature(httpx2.AsyncClient.get))"`), which gives `AsyncClient.get` the keyword `params`. The tests of `tests/test_metrics.py` already drive `harvest_github` through an `httpx2.MockTransport`, where a test reads the URL of the recorded request.
- GitHub REST "List public events for a user" (https://docs.github.com/en/rest/activity/events) documents the parameter `per_page` as "The number of results per page (max 100)", with a default of 30, which fixes 100 as the largest value of the one request.
- `harvest_github` loops over the whole JSON list of the answer and `save_activity` writes by `source_id`, so a merge at position 60 of a 100-event answer needs no code beyond the page size.
- `services/event-stream/README.md` describes the GitHub ingest of the harvester and names no page size, so no present document states the old value.

## Existing Tool Considered

The GitHub REST API of `/users/{username}/events/public` with `per_page` is the tool that covers the need: it gives the largest page of events in one request, and the http client of the service carries the parameter. No new library or component is needed, so the build cost is one keyword argument and two tests, about 2,000 tokens and a few minutes, and the keep cost is one constant. A pagination library (for example the `Link` header follower of another client) would add a dependency and more requests for a need that one parameter meets. Internal code deleted: none.

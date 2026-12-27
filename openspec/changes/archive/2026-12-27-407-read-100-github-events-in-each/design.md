# Design

## Context

See proposal.md - Why. The harvester of the event stream sends one GET request to `https://api.github.com/users/<GITHUB_USERNAME>/events/public` for each harvest, each `HARVEST_INTERVAL_SECONDS` (default 300 s), and writes each event of the JSON answer that maps to an item into the store (`services/event-stream/src/harvester.py`). The public feed reads the stored items whose type tag is `pr-merged` or `release` (`openspec/specs/public-feed/spec.md`). The request sets no query parameter today.

## Goals / Non-Goals

- Goals: one request for each harvest with the largest page the GitHub REST API gives; a merge or a release inside the first 100 events of the answer in the store; tests that prove both with no network.
- Non-Goals: a second request or a followed `Link` header; a metric or an alert for a window that still overflows; a change of the harvest interval, of the event mapping or of the feed query.

## Decisions

- **`params={"per_page": 100}` on the client call, not text in the URL.** httpx2 2.18.2 encodes the parameter, and the URL that the transport of a test records is the URL that the client sends. Rejected: a query string in the `url` f-string, which puts the parameter of a request beside the template that builds the URL and makes a test read the source instead of the request.
- **One request of 100 events.** The GitHub REST documentation of `/users/{username}/events/public` gives `per_page` a maximum of 100. Rejected: following `Link: rel="next"` for the rest of the window, because each page is one more request against the GitHub rate limit and the issue keeps one request for each harvest.
- **The loop over the answer stays as it is.** `harvest_github` already maps and stores each element of the JSON list and writes by `source_id`, so a merge at position 60 needs no code beyond the page size. Rejected: an explicit slice of the list, because the API already limits the list to the requested page and a position would then decide the fate of an event that the API sent.
- **No metric for a lost event.** The change covers the window that the issue measured: 100 events covered 39 minutes on 2026-12-27 against a harvest each 5 minutes. A window that still holds more than 100 events would leave no signal, and a new metric is a separate item for a case the issue does not report.

## Risks / Trade-offs

- [More than 100 events can still occur between two harvests] → the measurement of the issue needs 8 times the present rate of events to overflow the page; the harvest interval does not change.
- [The answer is about three times larger in each harvest] → it is still one request and one loop over the list; the tests use a 100-event answer, so the mapping and the storing of a full page run in `make test`.

## Migration Plan

The change rides the next image of the event stream. It sets no setting, needs no store migration and changes no manifest. Rollback is a revert of the commit: the harvester reads 30 events again.

## Open Questions

- **The scope label `scope/event-stream` of the intake note.** `.github/labels.yml` declares `scope/harvester` and no `scope/event-stream`, and its header says the file comes from the Copier answers `scopes` and `scope_descriptions` through `copier update`, not from a hand edit. This change adds no label: the scope of the roadmap item comes from the `scopes` answer of the template.

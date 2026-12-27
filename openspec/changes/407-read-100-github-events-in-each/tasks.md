# Tasks

## 1. Read 100 GitHub events in each harvest

Kind: behavior. Changes: `services/event-stream/src/harvester.py`, `services/event-stream/tests/test_store_and_harvester.py`.

- [ ] 1.1 Write failing tests for the scenarios of `specs/public-feed/spec.md`: the one request of a harvest is `https://api.github.com/users/<username>/events/public?per_page=100` with no other query parameter, also when the status is 500; and a merged pull request at position 60 of a 100-event answer is in the store with the tag `pr-merged`.
  - Verification: `$ make test` fails on the new tests and on no other
- [ ] 1.2 Send the events request of `harvest_github` with `params={"per_page": 100}`.
  - Verification: `$ make test && make lint`

## 2. Document the page size

Kind: documents. Changes: `services/event-stream/README.md`.

- [ ] 2.1 State in the description of the activity harvester that it reads up to 100 GitHub events in one request.
  - Verification: `$ pre-commit run --files services/event-stream/README.md`

## Workflow follow-up

- Pending an agent: confirm in the merged tree that the harvest asks for the page size with `uv run --directory services/event-stream pytest -k per_page` and post one comment with the test names and their result.
- Pending a person: the merge of the pull request.

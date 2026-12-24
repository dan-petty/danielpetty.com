# Tasks

## 1. Give each GitHub item a type tag

Kind: behavior. Changes: `services/event-stream/src/harvester.py`, `services/event-stream/src/db.py`, `services/event-stream/tests/test_store_and_harvester.py`.

- [x] 1.1 Write failing tests: a push, an opened pull request, a merged pull request and a release each have their type as the last tag, and an update of a stored item updates its tags.
  - Verification: `$ make test` fails on the base
- [x] 1.2 Add the type tag in `_parse_github_event`, and write the tags in the upsert of `save_activity`.
  - Verification: `$ make test`

## 2. Make the feed an allow list for public readers

Kind: behavior. Changes: `services/event-stream/src/db.py`, `services/event-stream/src/main.py`, `services/event-stream/src/settings.py`, `services/event-stream/tests/test_public_feed.py`, `services/event-stream/tests/test_settings.py`, `services/event-stream/tests/conftest.py`.

- [x] 2.1 Write failing tests for each scenario of `specs/public-feed/spec.md`.
  - Verification: `$ make test` fails on the base
- [x] 2.2 Add `get_github_work` to the store, the settings `SITE_URL` and `FEED_URL`, and the two headers of the route. Replace the copies of the row code in `db.py` with one function.
  - Verification: `$ make test && make lint`

## 3. Manifests and documents

Kind: other. Changes: `k8s/event-stream/kustomization.yaml`, `services/event-stream/README.md`.

- [x] 3.1 Set `SITE_URL` and `FEED_URL` in the ConfigMap `event-stream`.
  - Verification: `$ make k8s-policy`
- [x] 3.2 Describe the public feed, the two settings and the removal of a repository in the README of the service.
  - Verification: `$ make test`

## Workflow follow-up

- Pending an agent: after the deploy, read the live `/feed.json` through a port-forward. Limit: no item of another type, no item older than 14 days, and 0 matches of the host of the private site. A second agent posts the result in one comment before a route opens.
- Pending a person: the merge of the pull request.

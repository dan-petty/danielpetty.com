# Design

## Decisions

- Renew the one entry for 3 days with the same `id`, `paths` and `statement`.

## Rejected alternatives

- Set a read-only root in this change: it needs volumes for each written path and a live test of each pod, which is #115.
- A date after 2026-12-07: a longer entry is the decision of the owner.

# Design

## Decisions

- Use `Recreate`. The pod holds a `ReadWriteOnce` volume and runs as one replica, so two pods never run together. The update stops the old pod before it starts the new one. The Kubernetes documentation names `Recreate` for this case.

## Alternatives Rejected

- `maxUnavailable: 1` with `RollingUpdate`: rejected. It gives the same result as `Recreate`, with more fields.
- Pod affinity that puts both pods on one node: rejected. It ties the update to the scheduler and fails when the node has no room for both pods.

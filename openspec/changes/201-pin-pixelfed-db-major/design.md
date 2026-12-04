# Design

## Decisions

- Pin back to 17.11 and not forward to 18.6. The data directory is PostgreSQL 17, a major upgrade is not reversible without a backup, and none exists. The pin returns the pod to the image that wrote the data, so no data changes.
- Hold major updates with a Renovate package rule. A major update of a database image is a planned upgrade, and the rule keeps Renovate from opening it as a routine pull request. Minor, patch and digest updates stay automatic.
- Use `Recreate` for `event-stream`. The pod holds a `ReadWriteOnce` volume and runs as one replica, so two pods never run together. The update stops the old pod before it starts the new one.

## Alternatives Rejected

- Upgrade the data to PostgreSQL 18 now: rejected. The cluster has no backup (#34), and the upgrade of a single-instance cluster with no backup has no way back.
- `maxUnavailable: 1` with `RollingUpdate` for `event-stream`: rejected. It is the same as `Recreate`, with more fields. The Kubernetes documentation names `Recreate` for this case.
- Pod affinity that puts both pods on one node: rejected. It ties the update to the scheduler and fails when the node has no room for both pods.

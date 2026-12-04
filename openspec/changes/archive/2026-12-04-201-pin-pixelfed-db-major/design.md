# Design

## Decisions

- Pin back to 17.11 and not forward to 18.6. The data directory is PostgreSQL 17, a major upgrade is not reversible without a backup, and none exists. The pin returns the pod to the image that wrote the data, so no data changes.
- Hold major updates with a Renovate package rule. A major update of a database image is a planned upgrade, and the rule keeps Renovate from opening it as a routine pull request. Minor, patch and digest updates stay automatic.

## Alternatives Rejected

- Upgrade the data to PostgreSQL 18 now: rejected. The cluster has no backup (#34), and the upgrade of a single-instance cluster with no backup has no way back.

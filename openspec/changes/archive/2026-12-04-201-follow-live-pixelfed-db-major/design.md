# Design

## Decisions

- Pin forward to 18.6, the major that runs. The operator upgraded the data to PostgreSQL 18, and `pixelfed-db` reports PostgreSQL 18 data. A downgrade is refused by the operator and has no way back.
- Keep the Renovate hold on later majors from #203. A major update of a database image is a planned upgrade.

## Alternatives Rejected

- Keep the 17.11 pin: rejected. The webhook refuses it ("can't downgrade from major 18 to 17"), and Argo CD stays OutOfSync.
- Set the status back to 18 by hand and restore the 17 data: rejected. The upgrade is verified, and the PostgreSQL 17 copy stays in `pixelfed-db-copy-20261204` as the rollback.

# Proposal

## Why

Issue #201: the 17.11 pin of #203 cannot sync, because `status.pgDataImageInfo` of the Cluster held major 18. After a safety copy of the data directory, the status was set to major 17. The operator then ran its own major upgrade job, `pixelfed-db-1-major-upgrade`, and it completed. The data is now PostgreSQL 18.

## What Changes

- In `k8s/pixelfed/cluster.yaml`, set `imageName` to `ghcr.io/cloudnative-pg/postgresql:18.6@sha256:899d3ed526b659d77935dde0e6bf2d69dbbf17d3d8c6486ca8cfd04bd3c18533`, the image that runs.
- The change has no spec delta: it changes one manifest, and the live check in the tasks proves it. Set `skip_specs: true`.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Manifests: `k8s/pixelfed/cluster.yaml`

## Feasibility

- Premise confirmed on the live cluster on 2026-12-04: the Cluster is "Cluster in healthy state", `PG_VERSION` of the data directory is 18, `pixelfed-db-1` runs the 18.6 image, and database `pixelfed` has 133 public tables.
- The safety copy `pixelfed-db-copy-20261204` holds the PostgreSQL 17 data from before the upgrade: 2412 files and 629739996 bytes, same file list as the source.
- No backup of `pixelfed-db` exists yet (#34).

## Existing Tool Considered

CloudNativePG covers the major upgrade (declarative in-place upgrade). The change builds no own code and deletes no internal code.

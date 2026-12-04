# Proposal

## Why

Issue #34: the Pixelfed database `pixelfed-db` (claim `pixelfed-db-1`, class `local-path-retain`) holds the only copy of the data, and the media claim `pixelfed-storage` has no copy outside the cluster. A lost node loses both. The Job `pixelfed-setup` applies schema migrations at each new Pixelfed version, and a migration only goes forward, so a bad migration needs a database copy from a time before it. The operator upgrade of the database to PostgreSQL 18 (#201) had only a manual safety copy to fall back on.

## What Changes

- Add `k8s/pixelfed/backup.yaml`:
  - `ObjectStore` `pixelfed-db-store` of the Barman Cloud plugin: bucket `backups-danielpetty-com-pixelfed`, prefix `cnpg/pixelfed-db`, key pair of Secret `object-store-backup`, `retentionPolicy: 30d`.
  - `ScheduledBackup` `pixelfed-db-daily` with `method: plugin`, a base backup each day at 02:30 UTC and one at the first sync.
  - K8up `PodConfig` and `Schedule` `pixelfed-storage`: a backup each day, a prune and a check each Sunday, to the same bucket, run as user 33.
- In `k8s/pixelfed/cluster.yaml`, add the `plugins` entry `barman-cloud.cloudnative-pg.io` with `isWALArchiver: true`. The first sync restarts the single database pod once.
- In `k8s/pixelfed/pvc.yaml`, give claim `pixelfed-storage` the annotation `k8up.io/backup: "true"`. The database and Valkey claims get none.
- In `k8s/pixelfed/secrets.yaml`, add a `Password` generator, a `PushSecret` (`IfNotExists`, remote key `danielpetty-com-pixelfed.backup-restic`) and an `ExternalSecret` for the restic password `backup-restic`, as the other generated values do.
- In `k8s/pixelfed/networkpolicy.yaml`, add egress to namespace `object-store` on TCP 8333 for the database pods and for the K8up job pods, and egress to the API server on 6443 for the K8up job pods.
- In `README.md` and `ARCHITECTURE.md`, add the backup facts and the restore runbook for the database and the media.
- The change fits one pull request.

## Capabilities

### New Capabilities

- `pixelfed-backup`: the off-node backup of the Pixelfed database and media, its retention, its perimeter and its restore runbook.

### Modified Capabilities

None.

## Impact

- Manifests: `k8s/pixelfed/backup.yaml`, `cluster.yaml`, `pvc.yaml`, `secrets.yaml`, `networkpolicy.yaml`, `kustomization.yaml`.
- Documents: `README.md`, `ARCHITECTURE.md`.
- The store bucket has a quota of 30 GiB. The media claim holds 0.5 GiB of data and the database is small, so the quota is enough for the 30-day window today.

## Feasibility

- Read on the live cluster on 2026-12-04: namespace `danielpetty-com-pixelfed` has the label `backup-client: "true"` and Secret `object-store-backup` (keys `accessKey`, `secretKey`, synced by ExternalSecret of the tenant chart). Namespace `object-store` admits `backup-client` namespaces on TCP 8333, and Service `seaweedfs-s3` serves port 8333. CRDs `objectstores.barmancloud.cnpg.io` (plugin v0.16.0 in `cnpg-system`, operator 1.30.2) and `schedules.k8up.io` exist, and the K8up operator runs with `BACKUP_SKIP_WITHOUT_ANNOTATION=true`. No `ObjectStore`, `ScheduledBackup` or `Backup` exists for the namespace.
- The "Suspected block" of the issue (the bucket and key of dan-petty/homelab#86) is gone: the bucket claim, the Secret and the store label exist. The issue named #31 and #32 as dependencies: both are done, because Pixelfed runs.
- The condition `ContinuousArchiving` of the Cluster reads `True` today with no archive set, so it is no proof of an archive. The tasks use the `Backup` list and the first and last archived WAL.
- `kubectl apply --dry-run=server` accepted each new object, and `kubectl kustomize k8s` renders no object of kind `Secret`.

## Existing Tool Considered

The Barman Cloud plugin (Apache-2.0, maintained, installed in `cnpg-system`) covers the database, and K8up (Apache-2.0, installed in namespace `k8up`) covers the media claim. No single tool covers both. The change builds no own code and deletes no internal code. The Compose `make backup` target (#5, local only) stays.

# Proposal

## Why

The notes of `POST /api/notes` exist only in the SQLite store on claim `danielpetty-com/event-stream-data` (#33). The claim has two copies in the cluster, but a deleted claim, a bad write or a lost cluster loses the notes. The items of GitHub and RSS come back at the next harvest. The notes do not.

## What Changes

- Add the command `python -m src.backup`. It writes a consistent copy of the store to stdout.
- Add the K8up annotations `k8up.io/backupcommand` and `k8up.io/file-extension` to the `event-stream` pod. K8up runs the command and stores the output.
- Add `PodConfig` and `Schedule` `event-stream-backup`: a daily backup to bucket `backups-danielpetty-com`, a daily prune that keeps 7 daily, 4 weekly and 3 monthly snapshots, and a weekly check.
- Add the restic password `backup-restic` with the generator, the `PushSecret` and the `ExternalSecret` that the media backup uses.
- Add the egress policy of the K8up pods and the monthly restore test `k8up-restore-test` with its egress policy in namespace `danielpetty-com`.
- Add the restore steps of the event store to `README.md`.
- Delete `scripts/backup.sh` and the `backup` target of the `Makefile`. Remove exception ST5 and the wrong storage classes from `ARCHITECTURE.md`.
- The change fits one pull request.

## Capabilities

### New Capabilities

- `event-store-backup`: the consistent copy of the event store, its schedule and retention, the access of the backup pods, the restore steps and the monthly restore test.

### Modified Capabilities

None.

## Impact

- Code: `services/event-stream/src/backup.py` (new)
- Tests: `services/event-stream/tests/test_backup.py` (new)
- Manifests: `k8s/event-stream/`, `k8s/backup/restore-test/`
- Documents: `README.md`, `ARCHITECTURE.md`, `services/event-stream/README.md`
- Dependencies: none
- Deleted: `scripts/backup.sh` and the `backup` target

## Feasibility

**Premise verdict:** holds. Read on the live cluster on 2026-12-23.

- `kubectl get schedules.k8up.io -A` shows no Schedule in namespace `danielpetty-com`. The claim `event-stream-data` is `Bound`, 1Gi, `ReadWriteOnce`, class `longhorn`, and has no K8up annotation. Pod `event-stream` mounts it and uses 2.3 MiB of it.
- `ExternalSecret` `object-store-backup` is `SecretSynced`, the `SecretStore` `store` is `ReadWrite`, and the namespace has the label `backup-client: "true"`. The AppProject admits each kind that the change adds.
- K8up v2.16.1 runs with `BACKUP_SKIP_WITHOUT_ANNOTATION=true`. It names the output of a command backup `/<namespace>-<container><extension>` (`cmd/restic/main.go`). It stops the job when the command fails (`restic/kubernetes/pod_exec.go`).
- `kubectl apply --dry-run=server` admits each new object. It also admits a pod with the template of the `PodConfig`, a pod of the restore test and the two objects of the restore steps under the Pod Security level `restricted`.
- With restic 0.19.1 of the K8up image and 150 daily snapshots of the command output, `forget --prune` with the retention of the Schedule keeps 11 snapshots and deletes 139. `restore-volume.py` passes on the result.

## Existing Tool Considered

K8up (https://github.com/k8up-io/k8up), Apache-2.0, maintained, runs in the cluster. It covers the schedule, the encryption, the retention, the check and the restore. It has no copy method for SQLite, so the change adds `src/backup.py` with `sqlite3.Connection.backup` of the Python standard library: about 4,000 tokens and 30 minutes to build, keep and fix. The change deletes `scripts/backup.sh`.

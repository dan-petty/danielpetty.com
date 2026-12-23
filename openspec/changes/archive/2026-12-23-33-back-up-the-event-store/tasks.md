# Tasks

## 1. Add the backup command

Kind: behavior.

- [x] 1.1 Write the failing tests in `services/event-stream/tests/test_backup.py`: a copy during writes, a missing store and a file that is no database.
  - Verification: `$ make test` fails on the base
- [x] 1.2 Add `services/event-stream/src/backup.py`, and describe the command in `services/event-stream/README.md`.
  - Verification: `$ make test && make lint` passes

## 2. Add the backup manifests

Kind: manifests.

- [x] 2.1 Add `k8s/event-stream/backup.yaml` with `PodConfig` and `Schedule` `event-stream-backup`, the annotations of `deployment.yaml`, the restic password in `secrets.yaml` and the policy `event-stream-backup-egress` in `networkpolicy.yaml`.
  - Verification: `$ make k8s-policy` passes
- [x] 2.2 Add the CronJob `k8up-restore-test` of namespace `danielpetty-com`, its egress policy and its ConfigMap to `k8s/backup/restore-test/`.
  - Verification: `$ make k8s-policy` passes
- [x] 2.3 Run `kubectl apply --dry-run=server` on the render of namespace `danielpetty-com`. The API server accepts each object.
- [x] 2.4 In a scratch repository, store the output of the command with the restic binary of the K8up image, run the prune and `restore-volume.py`. The prune keeps 7 daily, 4 weekly and 3 monthly snapshots, and the restore test passes.

## 3. Correct the documents and delete the old path

Kind: documents and a deletion.

- [x] 3.1 Add the event store to "Backup and Restore" of `README.md`, with the restore steps. Run the program of the restore pod on a scratch folder: it puts a good file in the place of the store, and a bad file changes nothing.
- [x] 3.2 Delete `scripts/backup.sh`, the `backup` target and each text about them. Correct the storage classes, the backup entry and exception ST5 of `ARCHITECTURE.md`.
  - Verification: `$ ! git grep -n -E 'backup[.]sh|make backup' -- ':!openspec' && ! grep -n -E 'Automated Backups|ST5' ARCHITECTURE.md` passes

## Workflow follow-up

- Pending an agent: after the `event-stream` pod runs the image of this change, and less than 1 hour after the merge, start one backup with a K8up `Backup` that has the `backend` and the `podConfigRef` of the Schedule. It ends `Succeeded`, and the log line `backup finished` has `"errors": 0`. Then run `kubectl -n danielpetty-com create job --from=cronjob/k8up-restore-test k8up-restore-test-manual`. It ends `Complete`. A comment on #33 gives the row counts.
- Pending an agent: on the day after the merge, `kubectl -n danielpetty-com get prunes.k8up.io` shows a prune that `Succeeded`, and Prometheus has `k8up_jobs_successful_counter{exported_namespace="danielpetty-com",jobType="backup"}`.
- Pending a person: keep a copy of the `password` of Secret `danielpetty-com/backup-restic` outside the cluster, because only a person sees a secret value. This does not block the merge.
- Pending a person: the merge of the pull request.

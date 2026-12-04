# Tasks

## 1. Back up the database with the Barman Cloud plugin

Kind: manifests. Reads: `k8s/pixelfed/cluster.yaml`. Changes: `k8s/pixelfed/backup.yaml`, `k8s/pixelfed/cluster.yaml`, `k8s/pixelfed/kustomization.yaml`.

- [x] 1.1 Add `ObjectStore` `pixelfed-db-store` and `ScheduledBackup` `pixelfed-db-daily` to `k8s/pixelfed/backup.yaml`, and list the file in `k8s/pixelfed/kustomization.yaml`.
  - Verification: `$ kubectl kustomize k8s | grep -c 'kind: ObjectStore\|kind: ScheduledBackup'` prints 2
- [x] 1.2 In `k8s/pixelfed/cluster.yaml`, add the plugin `barman-cloud.cloudnative-pg.io` with `isWALArchiver: true` and `barmanObjectName: pixelfed-db-store`.
  - Verification: `$ kubectl kustomize k8s | grep -c 'barmanObjectName: pixelfed-db-store'` prints 1

## 2. Back up the media claim with K8up

Kind: manifests. Reads: `k8s/pixelfed/pvc.yaml`. Changes: `k8s/pixelfed/backup.yaml`, `k8s/pixelfed/pvc.yaml`, `k8s/pixelfed/secrets.yaml`.

- [x] 2.1 Add the annotation `k8up.io/backup: "true"` to claim `pixelfed-storage`, and `PodConfig` and `Schedule` `pixelfed-storage` to `k8s/pixelfed/backup.yaml`.
  - Verification: `$ grep -c 'k8up.io/backup' k8s/pixelfed/pvc.yaml` prints 1
- [x] 2.2 Add the `Password`, `PushSecret` and `ExternalSecret` `backup-restic` to `k8s/pixelfed/secrets.yaml`.
  - Verification: `$ kubectl kustomize k8s | grep -c 'danielpetty-com-pixelfed.backup-restic'` prints 2

## 3. Open the perimeter

Kind: manifests. Reads: `k8s/pixelfed/networkpolicy.yaml`. Changes: `k8s/pixelfed/networkpolicy.yaml`.

- [x] 3.1 Add NetworkPolicies `pixelfed-db-backup-egress` and `pixelfed-backup-egress`.
  - Verification: `$ kubectl kustomize k8s | grep -c 'name: pixelfed-db-backup-egress\|name: pixelfed-backup-egress'` prints 2

## 4. Validate the render and the live API server

Kind: manifests. Changes: none.

- [x] 4.1 Render the tree, and ask the API server to accept the new objects with no change.
  - Verification: `$ kubectl kustomize k8s | grep -c '^kind: Secret$'` prints 0, and `kubectl apply --dry-run=server -f <the new objects of the render>` prints `created (server dry run)` for each object

## 5. Document the backups and the restore

Kind: documents. Changes: `README.md`, `ARCHITECTURE.md`.

- [x] 5.1 Add section "Backup and Restore" to `README.md` with the table of the backups, the check and the restore of the database and of the media, and one line to `ARCHITECTURE.md`.
  - Verification: `$ rg -c 'bootstrap:|recoveryTarget|targetTime|APP_KEY|kind: Restore' README.md` prints a count of 5 or more

## Workflow follow-up

- An agent checks the live result after the merge and the Argo CD sync, within 30 minutes: `kubectl -n danielpetty-com-pixelfed get cluster pixelfed-db` shows `Cluster in healthy state`, `kubectl -n danielpetty-com-pixelfed get backups.postgresql.cnpg.io` lists a `completed` backup, `kubectl cnpg status pixelfed-db -n danielpetty-com-pixelfed` shows archived WAL files, `kubectl -n danielpetty-com-pixelfed get externalsecret backup-restic` is Ready, and `kubectl -n danielpetty-com-pixelfed get app` of Argo CD shows Synced. After 1 failed retry, the agent stops and comments the evidence on #34.
- An agent starts the first media backup with a K8up `Backup` object and checks `kubectl -n danielpetty-com-pixelfed get backups.k8up.io` for a completed one and `restic ls latest` for files under `app/public`, then deletes its own `Backup` object.
- An agent runs the restore drill of README.md once, deletes `pixelfed-db-restore` and the scratch claim, and comments the commands and the counts on #34. A second agent in a separate session compares the result with the criteria in one comment.
- An agent runs the check of the key of the namespace (`AccessDenied` on bucket `backups-danielpetty-com`) with a temporary pod, and removes the pod.
- An agent queries Prometheus for the last-backup series of `pixelfed-db` and the K8up series of the namespace, and comments the result on #34.
- The claim `pixelfed-db-copy-20261204` stays until the restore drill passes. An agent removes it then, after a second agent confirms the backup restores (#201).
- Pending a person: after the first sync, the owner reads the `password` of Secret `backup-restic` (seeing a secret value) and keeps a copy outside the cluster and the workstation.
- Pending a person: the merge of the pull request (outside homelab).

## Criteria

- Group 1: `kubectl -n danielpetty-com-pixelfed get backups.postgresql.cnpg.io` lists a completed base backup, and the archive holds WAL files.
- Group 2: `kubectl -n danielpetty-com-pixelfed get backups.k8up.io` lists a completed media backup.
- Group 3: the backups reach the store, and the key of the namespace gets `AccessDenied` on another bucket.
- Group 4: the render holds no Secret and the API server accepts the new objects.
- Group 5: README.md holds the restore runbook that the drill follows.

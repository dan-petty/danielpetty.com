## 1. Set the retention

Kind: manifests and documents.

- [x] 1.1 Set `retentionPolicy: 6d` in `ObjectStore` `pixelfed-db-store`, and correct the comment above it.
  - Verification: `$ kustomize build k8s | grep -n 'retentionPolicy: 6d'` prints one line, and `$ make k8s-policy` passes
- [x] 1.2 Correct the retention of the database in `README.md` and `ARCHITECTURE.md`, and the target time in the restore steps.
  - Verification: `$ ! git grep -nE '30d|30 days' -- README.md ARCHITECTURE.md k8s/pixelfed/backup.yaml openspec/specs/pixelfed-backup` passes

## Workflow follow-up

- Pending a person: the merge of the pull request, because this repository is outside homelab. The merge starts the deletion of the older base backups.
- Pending an agent: after the sync and one more daily backup, wait 35 minutes and run `kubectl -n danielpetty-com-pixelfed get backups.postgresql.cnpg.io`. The plugin removes each `Backup` object that the store does not hold. The list holds at most 7 daily base backups, and the newest one is `completed`. `status.serverRecoveryWindow` of `ObjectStore` `pixelfed-db-store` shows a first point of recovery that is 6 to 7 days old. Post the output on #370, with at most 1 retry. If the retry fails, stop and post the evidence. A second agent in a separate session compares the output with the acceptance criteria in one comment.

# Tasks

## 1. Leave lost+found out of the media backup

Kind: manifests. Changes: `k8s/pixelfed/backup.yaml`.

- [x] 1.1 Give the container `k8up` of `PodConfig` `pixelfed-backup` the variable `RESTIC_EXCLUDE` with the value `/data/*/lost+found`.
  - Verification: `$ kustomize build k8s | grep -A1 'name: RESTIC_EXCLUDE'` prints the value
- [x] 1.2 Run `k8up restic` of the pinned K8up image as user 33 on a tree with an unreadable `lost+found`, without and with the variable.
  - Verification: an agent runs the two backups in podman: `"errors": 2` without the variable and `"errors": 0` with it.

## 2. Document the exclusion

Kind: documents. Changes: `README.md`.

- [x] 2.1 Name the exclusion in section "Backup and Restore" of `README.md`.
  - Verification: `$ grep -c 'RESTIC_EXCLUDE' README.md` prints 1

## Workflow follow-up

- Pending an agent: after the first scheduled backup at 03:00 UTC after the sync, run the LogQL query `{namespace="danielpetty-com-pixelfed", container="backup"} |= "backup finished"` on a port-forward of Loki. The check passes when the line of that backup holds `"errors": 0`. Post one comment on #310 with the line. A second agent in a separate session compares the result with the acceptance criteria in 1 comment. A failed check stops the work with the output on #310, after at most 1 retry.
- Pending a person: the merge of the pull request (outside homelab).

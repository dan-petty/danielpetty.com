# Proposal: #310

## Why

Issue #310: each nightly K8up backup of namespace `danielpetty-com-pixelfed` logs `"errors": 2`. restic runs as user 33 and cannot read `lost+found` at the root of claim `pixelfed-storage`. K8up still records the Backup as `Succeeded`. The alert `BackupFinishedWithErrors` of dan-petty/homelab#1723 fires for each namespace whose backup log counts errors, so it fires for this namespace each day while the 2 errors stay.

## What Changes

- In `k8s/pixelfed/backup.yaml`, give the container `k8up` of `PodConfig` `pixelfed-backup` the variable `RESTIC_EXCLUDE` with the value `/data/*/lost+found`. The `PodConfig` objects of dan-petty/homelab use the same value.
- In `README.md`, name the exclusion in section "Backup and Restore".
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pixelfed-backup`: adds the requirement that the media backup leaves out the `lost+found` at the root of each claim.

## Impact

- The snapshots no longer name the `lost+found` of a claim root. restic could not read it, so the snapshots lose no data. A `lost+found` directory below the root of a claim stays in the backup.
- Each other path that restic cannot read still counts as an error.

## Acceptance Criteria

- The first backup after the sync logs `"errors": 0`.

## Feasibility

- Live cluster: each of the 4 backups from 2026-12-14 to 2026-12-17 logs `"errors": 2`. The only failed path is `/data/pixelfed-storage/lost+found`, one time during the scan and one time during the archival.
- Source of K8up v2.16.1, the image of the live operator: restic 0.19.1 reads no variable `RESTIC_EXCLUDE`. `cmd/restic/main.go` of K8up reads it and passes each value as `--exclude`. `operator/job/job.go` merges the pod spec of the PodConfig into the pod of each Job, and `operator/backupcontroller/executor.go` appends to the `env` of the container.
- The image `ghcr.io/k8up-io/k8up:v2.16.1` in podman, as user 33, on a tree with an unreadable `lost+found` at the claim root: `k8up restic --backupDir /data` logs `"errors": 2` without the variable and `"errors": 0` with it. A `lost+found` directory below the root stays in the snapshot.

## Existing Tool Considered

- K8up gives the variable `RESTIC_EXCLUDE` for the `--exclude` option of restic. The change builds nothing and deletes no internal code.

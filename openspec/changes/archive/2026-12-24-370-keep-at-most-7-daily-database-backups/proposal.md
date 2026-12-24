# Keep at most 7 daily backups of the Pixelfed database

## Why

`ScheduledBackup` `pixelfed-db-daily` takes a base backup each day, and `ObjectStore` `pixelfed-db-store` kept each one for 30 days (#370). That is about 31 daily backups. The owner set a maximum of 7 daily backups on 2026-12-23.

## What Changes

- `retentionPolicy` of `ObjectStore` `pixelfed-db-store` is `6d`, which keeps 7 base backups with one backup each day.
- A restore to a point in time reaches back 6 to 7 days, not 30 days.
- `README.md` and `ARCHITECTURE.md` give the new retention. The restore steps say that the target time must be inside it.
- The change fits one pull request.

## Capabilities

### Modified Capabilities

- `pixelfed-backup`: the store keeps at most 7 daily base backups of the database.

## Impact

`k8s/pixelfed/backup.yaml`, `README.md` and `ARCHITECTURE.md`. After the sync, the plugin deletes the older base backups and their WAL files in its next cycle. A revert does not bring them back.

## Feasibility

The premise holds, with one correction of the time of the deletion.

- **Count.** Barman 3.20.1 (`RecoveryWindowRetentionPolicy._backup_report`) keeps each backup that ended in the window, and the newest one that ended before it. That code ran with the times of the live daily backups and a window of 6 days, and it kept 7. With 7 days, it kept 8.
- **Time of the deletion.** The Barman Cloud plugin v0.16.0 (`internal/cnpgi/instance/retention.go`) applies the policy in a loop on the primary. The live interval is 1800 s, so the deletion does not wait for the next backup.
- **Live state.** On 2026-12-24, the namespace had 20 completed backups, and the first point of recovery was 2026-12-05.
- **Other users of the window.** The restore test recovers the newest backup, with no target time. No alert reads the first point of recovery.

## Existing Tool Considered

The Barman Cloud plugin of CloudNativePG (https://github.com/cloudnative-pg/plugin-barman-cloud), Apache-2.0 and maintained, applies the retention. The change builds no code and deletes no code.

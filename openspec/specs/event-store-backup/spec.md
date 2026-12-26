# event-store-backup Specification

## Purpose

The backup of the SQLite store of the event stream: how a consistent copy leaves the cluster, how long each copy stays, which access the backup pods have, and how a copy restores.

## Requirements

### Requirement: The backup command writes a consistent copy
The event stream SHALL provide the command `python -m src.backup`, which writes a consistent copy of the store at `EVENT_DB_PATH` to stdout while the service writes. The command MUST keep its temporary copy under `TMPDIR` and MUST delete it before it exits.

#### Scenario: A writer adds rows during the copy
- **WHEN** a test runs the command while another connection adds rows to the store
- **THEN** the output passes `PRAGMA integrity_check` and holds each row that was committed before the command started, and the directory `TMPDIR` is empty

### Requirement: A failed copy gives no output
The backup command MUST write no byte to stdout before the copy is complete, and it MUST exit with a code other than 0 on an error.

#### Scenario: The store is missing or is no database
- **WHEN** a test runs the command with an `EVENT_DB_PATH` that does not exist, or that is not an SQLite database
- **THEN** the exit code is not 0, stdout is empty, and the command makes no store file

### Requirement: K8up stores the output of the command each day
The pod of Deployment `event-stream` SHALL have the annotations `k8up.io/backupcommand: python -m src.backup` and `k8up.io/file-extension: .db`. Claim `event-stream-data` MUST NOT have the annotation `k8up.io/backup`. `Schedule` `event-stream-backup` SHALL run a backup each day and a check each week on bucket `backups-danielpetty-com`, with the restic password of Secret `backup-restic`.

#### Scenario: A completed backup holds the store
- **WHEN** an agent runs `kubectl -n danielpetty-com get backups.k8up.io,snapshots.k8up.io` after a run of the Schedule
- **THEN** a backup is `Succeeded` and less than 26 hours old, and a snapshot with the path `/danielpetty-com-event-stream.db` exists

### Requirement: The prune deletes each snapshot outside the retention
`Schedule` `event-stream-backup` SHALL run a prune each day that keeps at most 7 daily, 4 weekly and 3 monthly snapshots.

#### Scenario: The prune runs on old snapshots
- **WHEN** an agent runs `restic forget --prune --keep-daily 7 --keep-weekly 4 --keep-monthly 3` on a scratch repository with one snapshot for each of 150 days
- **THEN** at most 14 snapshots stay

### Requirement: The restic password is generated once
Secret `danielpetty-com/backup-restic` SHALL come from a `Password` generator, a `PushSecret` with `updatePolicy: IfNotExists` and `deletionPolicy: None`, and an `ExternalSecret`. No file of the repository MAY hold its value.

#### Scenario: The sync makes the Secret
- **WHEN** an agent runs `kubectl -n danielpetty-com get externalsecret backup-restic` after the sync
- **THEN** the output shows `SecretSynced`, and the agent never prints the value

### Requirement: The backup pods have only the access that they need
The K8up pods of namespace `danielpetty-com` SHALL have egress to CoreDNS, to namespace `object-store` on TCP 8333 and to TCP 6443 of each IPv4 address except the metadata address `169.254.169.254`, because no selector names the API server. They SHALL have no other egress. They SHALL run as user 1001 and meet the Pod Security level `restricted`.

#### Scenario: The API server admits the objects
- **WHEN** an agent runs `kubectl apply --dry-run=server` on the render of namespace `danielpetty-com` and on a pod with the template of `PodConfig` `event-stream-backup`
- **THEN** the API server accepts each object and gives no Pod Security warning

### Requirement: The event store has a monthly restore test
Namespace `danielpetty-com` SHALL hold the CronJob `k8up-restore-test`. Each month it SHALL restore the newest snapshot into an `emptyDir` and check the file `/danielpetty-com-event-stream.db`: the integrity check says `ok`, and `activities` holds one or more rows. The Job MUST end Failed when a check fails.

#### Scenario: The policy finds the test
- **WHEN** an agent runs `make k8s-policy`
- **THEN** the target passes, and it fails when the CronJob is not in the render

### Requirement: README.md holds the restore steps of the event store
`README.md` SHALL hold the steps that restore a snapshot into claim `event-stream-data`. The steps MUST check the restored file before they change the store, and they MUST leave no `-wal` or `-shm` file of the old store under the name of the new one.

#### Scenario: A drill restores the store
- **WHEN** an agent restores the newest snapshot into a scratch claim with the `Restore` object of `README.md`
- **THEN** `PRAGMA integrity_check` says `ok`, and the number of rows in `activities` equals the live number at the time of the backup

### Requirement: The restore test of the event store only reads
The CronJob `k8up-restore-test` of namespace `danielpetty-com` SHALL read the store with Secret `object-store-restore`, whose key can only list and get the objects of bucket `backups-danielpetty-com`. It SHALL run restic with `--no-lock`, outside the time of the daily prune.

#### Scenario: The policy checks the key and the time
- **WHEN** an agent runs `make k8s-policy`
- **THEN** the target passes, and it fails when the CronJob names Secret `object-store-backup` or starts at 06:30 UTC

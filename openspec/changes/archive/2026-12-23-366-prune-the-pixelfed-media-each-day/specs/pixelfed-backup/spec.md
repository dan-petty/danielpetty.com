## MODIFIED Requirements

### Requirement: The media claim goes to the store with K8up
Claim `pixelfed-storage` SHALL have the annotation `k8up.io/backup: "true"`, and the database and Valkey claims MUST have none. `Schedule` `pixelfed-storage` SHALL run a backup each day, a prune each day and a check each week to the bucket of the namespace, with the restic password of Secret `backup-restic`, and `PodConfig` `pixelfed-backup` SHALL run the jobs as user and group 33 with `runAsNonRoot`, no privilege escalation, all capabilities dropped and the seccomp profile `RuntimeDefault`.

#### Scenario: A completed media backup lists the media files
- **WHEN** an agent runs `kubectl -n danielpetty-com-pixelfed get backups.k8up.io` and `kubectl -n danielpetty-com-pixelfed get snapshots.k8up.io` after the first Schedule run
- **THEN** the list holds a backup that is completed and less than 26 hours old, and a snapshot of the claim exists

#### Scenario: The repository holds no more daily copies than the retention
- **WHEN** an agent runs `kubectl -n danielpetty-com-pixelfed get snapshots.k8up.io` after the prune of a day
- **THEN** the list holds a maximum of 7 daily and 4 weekly snapshots

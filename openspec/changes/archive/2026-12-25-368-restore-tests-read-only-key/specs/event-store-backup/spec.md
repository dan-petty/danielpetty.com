## ADDED Requirements

### Requirement: The restore test of the event store only reads
The CronJob `k8up-restore-test` of namespace `danielpetty-com` SHALL read the store with Secret `object-store-restore`, whose key can only list and get the objects of bucket `backups-danielpetty-com`. It SHALL run restic with `--no-lock`, outside the time of the daily prune.

#### Scenario: The policy checks the key and the time
- **WHEN** an agent runs `make k8s-policy`
- **THEN** the target passes, and it fails when the CronJob names Secret `object-store-backup` or starts at 06:30 UTC

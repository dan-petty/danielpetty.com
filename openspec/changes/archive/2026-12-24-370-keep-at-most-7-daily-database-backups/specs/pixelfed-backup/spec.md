## MODIFIED Requirements

### Requirement: The database archives its WAL and takes a daily base backup
The `pixelfed-db` Cluster SHALL carry the plugin `barman-cloud.cloudnative-pg.io` with `isWALArchiver: true` and `parameters.barmanObjectName: pixelfed-db-store`. `ObjectStore` `pixelfed-db-store` SHALL name the bucket `backups-danielpetty-com-pixelfed` with the prefix `cnpg/pixelfed-db`, the key pair of Secret `object-store-backup` and `retentionPolicy: 6d`. `ScheduledBackup` `pixelfed-db-daily` SHALL run a base backup each day with `method: plugin`.

#### Scenario: The render and the live API server accept the objects
- **WHEN** an agent runs `kubectl kustomize k8s` and `kubectl apply --dry-run=server` on the new objects of `k8s/pixelfed/backup.yaml`
- **THEN** the render holds no object of kind `Secret`, each remote key of a `PushSecret` starts with `danielpetty-com-pixelfed.`, and the API server accepts each new object

#### Scenario: A completed backup and an archived WAL exist after the sync
- **WHEN** an agent runs `kubectl -n danielpetty-com-pixelfed get backups.postgresql.cnpg.io` and `kubectl cnpg status pixelfed-db -n danielpetty-com-pixelfed` after the sync
- **THEN** the list holds a backup in phase `completed` that is less than 26 hours old, and the status shows a first and a last archived WAL file

#### Scenario: The store holds at most 7 daily base backups
- **WHEN** an agent runs `kubectl -n danielpetty-com-pixelfed get backups.postgresql.cnpg.io` 35 minutes or more after a daily backup
- **THEN** the list holds at most 7 backups in phase `completed`, and the newest one is less than 26 hours old

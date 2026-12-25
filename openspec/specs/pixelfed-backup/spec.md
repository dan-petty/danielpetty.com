# pixelfed-backup Specification

## Purpose

The off-node backup of the hosted Pixelfed: how the database and the media volume reach the object store of the cluster, how long each copy stays, which pods may reach the store, and how an operator restores each copy.

## Requirements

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

### Requirement: The media claim goes to the store with K8up
Claim `pixelfed-storage` SHALL have the annotation `k8up.io/backup: "true"`, and the database and Valkey claims MUST have none. `Schedule` `pixelfed-storage` SHALL run a backup each day, a prune each day and a check each week to the bucket of the namespace, with the restic password of Secret `backup-restic`, and `PodConfig` `pixelfed-backup` SHALL run the jobs as user and group 33 with `runAsNonRoot`, no privilege escalation, all capabilities dropped and the seccomp profile `RuntimeDefault`.

#### Scenario: A completed media backup lists the media files
- **WHEN** an agent runs `kubectl -n danielpetty-com-pixelfed get backups.k8up.io` and `kubectl -n danielpetty-com-pixelfed get snapshots.k8up.io` after the first Schedule run
- **THEN** the list holds a backup that is completed and less than 26 hours old, and a snapshot of the claim exists

#### Scenario: The repository holds no more daily copies than the retention
- **WHEN** an agent runs `kubectl -n danielpetty-com-pixelfed get snapshots.k8up.io` after the prune of a day
- **THEN** the list holds a maximum of 7 daily and 4 weekly snapshots

### Requirement: The restic password is generated once and stays in the store
Secret `backup-restic` SHALL come from a `Password` generator, a `PushSecret` with `updatePolicy: IfNotExists` and `deletionPolicy: None`, and an `ExternalSecret`. No file of the repository MAY hold its value.

#### Scenario: The sync makes the Secret
- **WHEN** an agent runs `kubectl -n danielpetty-com-pixelfed get externalsecret backup-restic -o jsonpath='{.status.conditions[?(@.type=="Ready")].status}'` after the sync
- **THEN** the command prints `True`, and the agent never prints the value

### Requirement: Only the backup pods reach the object store
The database pods and the K8up job pods SHALL have egress to namespace `object-store` on TCP 8333, and the K8up job pods SHALL have egress to the API server on TCP 6443. No rule MUST give them HTTPS egress to the internet.

#### Scenario: The key of the namespace cannot read another bucket
- **WHEN** an agent starts a temporary pod with the label `k8upjob: "true"` and the key of Secret `object-store-backup`, and lists bucket `backups-danielpetty-com`
- **THEN** the store returns `AccessDenied`

### Requirement: README.md holds the restore runbook
`README.md` SHALL hold the restore steps of the database (a new Cluster with `bootstrap.recovery`, `recoveryTarget.targetTime` and the plugin as `externalClusters` source) and of the media (a K8up `Restore` into a scratch claim), and it MUST name the offline copy of `APP_KEY` and of the restic password.

#### Scenario: The runbook names the recovery fields
- **WHEN** an agent runs `rg -n 'bootstrap:|recoveryTarget|targetTime|APP_KEY|kind: Restore' README.md`
- **THEN** the output holds each of these terms in section "Backup and Restore"

#### Scenario: A restore drill recovers the data
- **WHEN** an agent recovers a new Cluster `pixelfed-db-restore` with `targetTime` before the last run of Job `pixelfed-setup`, and restores the media snapshot into a scratch claim
- **THEN** the row counts of `users`, `statuses` and `media` equal the live counts (each post after the target time noted), the file count of the scratch claim equals the live count, and the agent deletes the drill Cluster and the scratch claim

### Requirement: The K8up pods wait for the object store
`PodConfig` `pixelfed-backup` SHALL give each K8up pod the init container `wait-for-object-store`, which waits for TCP 8333 of `seaweedfs-s3.object-store.svc.cluster.local` with a limit of 300 s. The init container SHALL run as the user of the pod with no privilege escalation, a read-only root filesystem and all capabilities dropped.

#### Scenario: The render of the tree passes the policy
- **WHEN** `make k8s-policy` runs on the tree
- **THEN** it exits 0, and the same target fails on `PodConfig` `danielpetty-com-pixelfed/pixelfed-backup` when its init container is removed

#### Scenario: A K8up pod reaches the store at its first start
- **WHEN** a one-off K8up `Backup` runs after the sync with the backend and the `podConfigRef` of Schedule `pixelfed-storage`
- **THEN** `kubectl -n danielpetty-com-pixelfed get pods -l k8upjob=true` shows the init container `wait-for-object-store` and `restartCount` 0 for each new pod

### Requirement: A policy check keeps the wait of the K8up pods
`make k8s-policy` SHALL read the render of `k8s/` as one input. It SHALL fail when a K8up `PodConfig` sets no init container `wait-for-object-store`. It SHALL also fail when a `Schedule` job or a one-off K8up job reads no `PodConfig` of the render in its namespace. The CI workflow MUST run the target for each pull request.

#### Scenario: The policy refuses a K8up pod with no wait
- **WHEN** `conftest verify -p policy` runs the unit tests of `policy/backup_test.rego`
- **THEN** a `PodConfig` with no init container list, an empty or null list, no template or only another init container gets a deny, and a `PodConfig` with the init container `wait-for-object-store` gets none

#### Scenario: The policy refuses a K8up job with no PodConfig
- **WHEN** the same unit tests run
- **THEN** a `Schedule` job and a one-off `Backup` get a deny when they read no `podConfigRef`, or when their reference names a `PodConfig` that is missing or in another namespace
- **AND** a job `podConfigRef` with an empty name gets a deny under a valid `Schedule` reference, and a job with a null `podConfigRef` reads the reference of the `Schedule`

### Requirement: The media backup leaves out lost+found
`PodConfig` `pixelfed-backup` SHALL give the container `k8up` the variable `RESTIC_EXCLUDE` with the value `/data/*/lost+found`, so restic leaves out the `lost+found` at the root of each claim and no other path.

#### Scenario: A media backup finishes with no error
- **WHEN** an agent reads the `backup finished` line of the first backup of namespace `danielpetty-com-pixelfed` after the sync
- **THEN** the line holds `"errors": 0`

### Requirement: The media backup has a monthly restore test
Namespace `danielpetty-com-pixelfed` SHALL hold the CronJob `k8up-restore-test`. Each month it SHALL restore the newest snapshot of `Schedule` `pixelfed-storage` into an `emptyDir`, compare the restored files with the file list of the snapshot, and read the known record `/data/pixelfed-storage/oauth-private.key`. The Job MUST end Failed when a check fails.

#### Scenario: The known record is absent
- **WHEN** `python3 -m unittest discover -s k8s/backup/restore-test -p 'test_*.py'` runs the volume test with a snapshot that lacks the known record
- **THEN** the program prints the path of the record and exits with a non-zero status

#### Scenario: The render holds the test
- **WHEN** an agent runs `kustomize build k8s | grep -A3 'kind: CronJob'`
- **THEN** the output names `k8up-restore-test` in namespace `danielpetty-com-pixelfed`

### Requirement: The database backup has a monthly restore test
Namespace `danielpetty-com-pixelfed` SHALL hold the CronJob `pixelfed-db-restore-test`. Each month it SHALL recover the scratch Cluster `pixelfed-db-restore` from `ObjectStore` `pixelfed-db-store-restore` with no WAL archiver, run one `psql` query for a row in `users`, and delete the scratch objects. The Job MUST end Failed when the query fails, and MUST still delete the scratch objects.

#### Scenario: The query fails
- **WHEN** `python3 -m unittest discover -s k8s/backup/restore-test -p 'test_*.py'` runs the database test with a query that gives no row
- **THEN** the program exits with a non-zero status after it deletes the scratch Cluster

### Requirement: A source with no restore test fails the policy
`policy/restore_test.rego` SHALL fail the render when a `Schedule` has no CronJob `k8up-restore-test`, when an `ObjectStore` has no CronJob `<cluster>-restore-test`, when a test is suspended, or when a scratch Cluster template sets `isWALArchiver: true`. An `ObjectStore` that only a scratch Cluster template names SHALL need no test.

#### Scenario: The policy runs
- **WHEN** an agent runs `make k8s-policy`
- **THEN** the unit tests and the check of the render pass

### Requirement: The tenant ships no Role or RoleBinding
The render of `k8s/` SHALL hold no `Role` and no `RoleBinding`, because the AppProject of the tenant refuses them. The admin side SHALL grant the API access of the restore tests.

#### Scenario: The render holds a Role
- **WHEN** an agent runs `make k8s-policy` on a render that holds a `Role`
- **THEN** the policy fails and names the Role

### Requirement: The restore tests read with a read-only key
Each restore test of the render SHALL read the object store with Secret `object-store-restore` of its namespace and MUST NOT read Secret `object-store-backup`. The key of that Secret has only `s3:GetObject` and `s3:ListBucket` on the bucket of the namespace. An `ExternalSecret` of the render SHALL write the Secret from the secret store, where the admin side puts the key. The volume test program SHALL run each restic command with `--no-lock`.

#### Scenario: The policy refuses the key of the backups
- **WHEN** `conftest verify -p policy` runs the unit tests of `policy/restore_test_test.rego`
- **THEN** a test CronJob with Secret `object-store-backup`, a scratch Cluster template with that Secret and a volume test with no Secret `object-store-restore` get a deny

#### Scenario: A restic command would write a lock
- **WHEN** `python3 -m unittest discover -s k8s/backup/restore-test -p 'test_*.py'` runs the volume test with a restic that refuses to write a lock
- **THEN** the test passes, and each restic command has `--no-lock` and no `--retry-lock`

#### Scenario: The key cannot write
- **WHEN** an agent runs `restic snapshots --no-lock` and `restic backup` with the key of Secret `object-store-restore` on the bucket of the namespace after the sync
- **THEN** the first command lists the snapshots, and the second command reports `Access Denied`

### Requirement: The scratch Cluster reads its own store
`ObjectStore` `pixelfed-db-store-restore` SHALL have the path of `ObjectStore` `pixelfed-db-store` and the key pair of Secret `object-store-restore`. The template of the scratch Cluster SHALL name this store and no other one.

#### Scenario: The policy refuses another store
- **WHEN** `conftest verify -p policy` runs the unit tests of `policy/restore_test_test.rego`
- **THEN** a scratch Cluster template gets a deny when it names the `ObjectStore` of its source, an `ObjectStore` that is not in the render, or an `ObjectStore` with a path that no Cluster writes

### Requirement: The volume restore tests stay out of the time of the prune
A volume restore test SHALL start 14 h or more after the start of the daily prune of its repository, because it reads the repository with no lock. It SHALL name the time zone `Etc/UTC`, the zone of the prune. Its latest start and its longest run SHALL end before the next prune. `make k8s-policy` SHALL fail for another time.

#### Scenario: A test can meet the prune
- **WHEN** `conftest verify -p policy` runs the unit tests of `policy/restore_test_test.rego`
- **THEN** a volume test 90 minutes after the prune, a volume test whose latest start reaches the next prune, a test with no start deadline, a test with no fixed time and a test in another time zone get a deny
- **AND** a test 15.5 h after the prune with a start deadline of 7 h gets none

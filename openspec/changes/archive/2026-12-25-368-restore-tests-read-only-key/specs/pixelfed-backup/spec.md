## ADDED Requirements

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

## MODIFIED Requirements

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

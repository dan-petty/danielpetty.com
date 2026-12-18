## ADDED Requirements

### Requirement: The media backup has a monthly restore test
Namespace `danielpetty-com-pixelfed` SHALL hold the CronJob `k8up-restore-test`. Each month it SHALL restore the newest snapshot of `Schedule` `pixelfed-storage` into an `emptyDir`, compare the restored files with the file list of the snapshot, and read the known record `/data/pixelfed-storage/oauth-private.key`. The Job MUST end Failed when a check fails.

#### Scenario: The known record is absent
- **WHEN** `python3 -m unittest discover -s k8s/backup/restore-test -p 'test_*.py'` runs the volume test with a snapshot that lacks the known record
- **THEN** the program prints the path of the record and exits with a non-zero status

#### Scenario: The render holds the test
- **WHEN** an agent runs `kustomize build k8s | grep -A3 'kind: CronJob'`
- **THEN** the output names `k8up-restore-test` in namespace `danielpetty-com-pixelfed`

### Requirement: The database backup has a monthly restore test
Namespace `danielpetty-com-pixelfed` SHALL hold the CronJob `pixelfed-db-restore-test`. Each month it SHALL recover the scratch Cluster `pixelfed-db-restore` from `ObjectStore` `pixelfed-db-store` with no WAL archiver, run one `psql` query for a row in `users`, and delete the scratch objects. The Job MUST end Failed when the query fails, and MUST still delete the scratch objects.

#### Scenario: The query fails
- **WHEN** `python3 -m unittest discover -s k8s/backup/restore-test -p 'test_*.py'` runs the database test with a query that gives no row
- **THEN** the program exits with a non-zero status after it deletes the scratch Cluster

### Requirement: A source with no restore test fails the policy
`policy/restore_test.rego` SHALL fail the render when a `Schedule` has no CronJob `k8up-restore-test`, when an `ObjectStore` has no CronJob `<cluster>-restore-test`, when a test is suspended, or when a scratch Cluster template sets `isWALArchiver: true`.

#### Scenario: The policy runs
- **WHEN** an agent runs `make k8s-policy`
- **THEN** the unit tests and the check of the render pass

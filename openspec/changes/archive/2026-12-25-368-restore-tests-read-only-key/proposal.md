# Give the restore tests a read-only key

## Why

The monthly restore tests read Secret `object-store-backup`, whose S3 policy allows `s3:*` on the backup bucket of the namespace (#368). A restore test only reads. With that key, a compromised image in a test pod can delete each snapshot and each database backup of the bucket.

## What Changes

- The two volume tests read Secret `object-store-restore`, whose key can only list and get the objects of the bucket of its namespace.
- The database test recovers from the new `ObjectStore` `pixelfed-db-store-restore`, which has the path of `pixelfed-db-store` and the read-only key.
- restic runs with `--no-lock`, because the key can write no lock. The volume tests start at 20:30 UTC and not at 06:30, and a late start of at most 7 h is allowed, so no test runs at the time of the daily prune.
- `make k8s-policy` checks the key, the store, the time and the time zone of the tests.
- An `ExternalSecret` in each namespace reads the key from the secret store and writes Secret `object-store-restore`.
- The change fits one pull request of this repository. dan-petty/homelab#2290 makes the S3 identities and puts each key into the secret store, because the AppProject of the tenant admits no object in namespace `object-store`.

## Capabilities

### Modified Capabilities

- `pixelfed-backup`: the restore tests of the media and of the database read with a read-only key, and the policy checks this.
- `event-store-backup`: the restore test of the event store reads with a read-only key, outside the time of the prune.

## Impact

`k8s/backup/restore-test/`, `policy/restore_test.rego` and `README.md`. The two `ExternalSecret` objects need the keys of dan-petty/homelab#2290 in the secret store: with no key, they are not Ready, the Application of the tenant is Degraded, and a volume test pod does not start.

## Feasibility

The premise holds. A local SeaweedFS 4.59 (the version of the cluster) had a policy with only `s3:GetObject` and `s3:ListBucket` on one bucket.

- **restic 0.19.1** (the binary of the K8up image v2.16.1): `snapshots`, `restore --verify` and `ls` pass with `--no-lock`. With no `--no-lock`, `snapshots` stops with `unable to create lock in backend: client.PutObject: Access Denied`.
- **Barman 3.20.1** (the version of the sidecar of the Barman Cloud plugin v0.16.0): `barman-cloud-backup-list`, `barman-cloud-restore` and `barman-cloud-wal-restore` pass, and a PostgreSQL server recovered from that backup answered the query.
- **Writes**: `PutObject`, `DeleteObject`, `CopyObject`, `CreateMultipartUpload`, `barman-cloud-wal-archive` and a list of another bucket got `AccessDenied`.
- **Plugin v0.16.0**: a Cluster with no plugin in `plugins` runs no check of a backup destination (`internal/cnpgi/restore/restore.go`), and the Role of the plugin names the Secrets of the store of the recovery (`internal/cnpgi/operator/specs/role.go`).

## Existing Tool Considered

restic has `--no-lock`, and the SeaweedFS operator has `S3Policy`. Both are open and maintained. dan-petty/homelab uses this pattern for identity `restore-devops`. The change deletes the setting `RETRY_LOCK` of the test program.

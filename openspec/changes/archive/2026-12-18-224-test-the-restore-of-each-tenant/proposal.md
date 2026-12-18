# Proposal: #224

## Why

Issue #224: namespace `danielpetty-com-pixelfed` has two backup sources and no restore test for either. The K8up `Schedule` `pixelfed-storage` has no CronJob `k8up-restore-test`, and the Cluster `pixelfed-db` has no CronJob `pixelfed-db-restore-test`. The alert `BackupRestoreTestStale` of dan-petty/homelab selects each source by its labels and fires for both until a test passes.

## What Changes

- Add `k8s/backup/restore-test/restore-volume.py` and `restore-database.py`, the generic programs of dan-petty/homelab#1554, with their unit tests.
- Add the CronJobs `k8up-restore-test` (day 1) and `pixelfed-db-restore-test` (day 9), the ServiceAccount, Role, RoleBinding and NetworkPolicies that they need, and the scratch Cluster template.
- Add `policy/restore_test.rego`: it fails the render when a source has no test, when a test is suspended, or when a scratch Cluster archives WAL.
- Document the tests in `README.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pixelfed-backup`: adds the requirements for the monthly restore tests.

## Impact

- Each month one pod reads the K8up repository, and one scratch Cluster recovers from the Barman Cloud backup and is deleted. The tests change no snapshot, no live claim and no live Cluster.
- The alert rule stays in dan-petty/homelab.

## Acceptance Criteria

- The render holds the CronJobs `k8up-restore-test` and `pixelfed-db-restore-test`.
- A restore test ends with a failed Job when its known record is absent.

## Feasibility

- Live cluster: namespace `danielpetty-com-pixelfed` holds the `Schedule` `pixelfed-storage` and the Cluster `pixelfed-db`, and no restore test. The claim `pixelfed-storage` holds `oauth-private.key`, and the database `pixelfed` holds a row in `users`.
- dan-petty/homelab#1554 is merged. The programs run in dan-petty/homelab for 7 sources.
- `kustomize build k8s | kubectl apply --dry-run=server -f -` accepts the new objects.

## Existing Tool Considered

- K8up (Apache-2.0) restores a snapshot, but its check reads the repository structure and no record. The change copies the two programs of dan-petty/homelab (about 700 lines, standard library only) and their tests. The cost to build a new program is about 40k tokens and a day of work. The cost to copy and keep these is about 6k tokens and 2 hours.

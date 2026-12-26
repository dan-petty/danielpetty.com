## 1. Run restic with no lock

Kind: behavior.

- [x] 1.1 Let the fake restic of `test_restore_test.py` refuse a command with no `--no-lock`, and assert that no command has `--retry-lock`.
  - Verification: `$ python3 -m unittest discover -s k8s/backup/restore-test -p 'test_*.py'`
- [x] 1.2 Pass `--no-lock` to each restic command of `restore-volume.py`, and delete the setting `RETRY_LOCK`.
  - Verification: `$ ! grep -rnE 'RETRY_LOCK|"--retry-lock",' k8s/backup/restore-test/restore-volume.py`

## 2. Check the key, the store and the time

Kind: behavior.

- [x] 2.1 Write the unit tests of the rules in `policy/restore_test_test.rego`.
  - Verification: `$ conftest verify -p policy`
- [x] 2.2 Write the rules in `policy/restore_test.rego`.
  - Verification: `$ conftest verify -p policy`

## 3. Change the tests to the read-only key

Kind: manifests and documents.

- [x] 3.1 Read Secret `object-store-restore` in the two volume tests, and start them at 20:30 UTC with a start deadline of 7 h.
  - Verification: `$ make k8s-policy`
- [x] 3.2 Read the key of each namespace from the secret store with an `ExternalSecret`.
  - Verification: `$ make k8s-policy`
- [x] 3.3 Add `ObjectStore` `pixelfed-db-store-restore`, and name it in the template of the scratch Cluster.
  - Verification: `$ make k8s-policy`
- [x] 3.4 Give the key, the lock and the times in the section "Restore Tests" of `README.md`.
  - Verification: `$ grep -n 'object-store-restore' README.md`

## Workflow follow-up

- Pending a person: the merge of the pull request, because this repository is outside homelab. Merge it after dan-petty/homelab#2290 is merged and synced: PushSecret `restore-danielpetty-com` and PushSecret `restore-danielpetty-com-pixelfed` of namespace `object-store` are `Synced`.
- Pending an agent: after the merge and the sync, read `kubectl -n <namespace> get externalsecret object-store-restore` in both namespaces, which shows `SecretSynced`, and print no value. In a scratch pod of each namespace, run `restic snapshots --no-lock` on the bucket of the namespace, which passes, `restic snapshots --no-lock` on the other bucket and `restic backup` on the bucket of the namespace, which both report `Access Denied`. Then run each of the three tests with `kubectl -n <namespace> create job --from=cronjob/<name> <name>-manual`, outside 04:00 to 06:00 UTC. Each Job ends `Complete`. Post the output on #368, with at most 1 retry. If the retry fails, stop and post the evidence. A second agent in a separate session compares the output with the acceptance criteria in one comment.

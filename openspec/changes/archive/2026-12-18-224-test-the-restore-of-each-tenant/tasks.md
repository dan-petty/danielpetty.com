# Tasks

## 1. Programs and tests

Kind: code. Changes: `k8s/backup/restore-test/`, `Makefile`.

- [x] 1.1 Copy `restore-volume.py`, `restore-database.py` and their tests from dan-petty/homelab#1554, and run the tests with `make k8s-policy`.
  - Verification: `$ python3 -m unittest discover -s k8s/backup/restore-test -p 'test_*.py'` prints `OK`

## 2. Manifests and policy

Kind: manifests. Changes: `k8s/backup/restore-test/`, `k8s/kustomization.yaml`, `policy/`.

- [x] 2.1 Add the two CronJobs, the RBAC, the NetworkPolicies and the scratch Cluster template, and list them in `k8s/kustomization.yaml`.
  - Verification: `$ kustomize build k8s | kubectl apply --dry-run=server -f -` accepts each object
- [x] 2.2 Add `policy/restore_test.rego` with its unit tests.
  - Verification: `$ make k8s-policy` passes

## 3. Document

Kind: documents. Changes: `README.md`.

- [x] 3.1 Add the section "Restore Tests" to section "Backup and Restore".
  - Verification: `$ grep -c 'k8up-restore-test' README.md` prints 1 or more

## Workflow follow-up

- Pending a person: the merge of the pull request (outside homelab).
- Pending an agent: after the sync, create one Job from each CronJob (`kubectl -n danielpetty-com-pixelfed create job --from=cronjob/<name> <name>-manual`), read its log, and delete it. Each Job ends Complete and prints its known record. Post one comment on #224 with the result.

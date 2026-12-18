# Tasks

## 1. Policy

Kind: code. Changes: `policy/`.

- [x] 1.1 Add the failing unit tests, then the rule that fails a Role or a RoleBinding.
  - Verification: `$ conftest verify -p policy` passes

## 2. Manifests and document

Kind: manifests. Changes: `k8s/backup/restore-test/`, `README.md`.

- [x] 2.1 Remove the Role and the RoleBinding, and document where the admin side holds them.
  - Verification: `$ kustomize build k8s | grep -c 'kind: Role'` prints 0

## Workflow follow-up

- Pending an agent: after the pull request of dan-petty/homelab merges, create one Job from `pixelfed-db-restore-test`, read its log and delete it.

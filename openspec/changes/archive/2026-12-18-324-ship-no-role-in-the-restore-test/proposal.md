# Proposal: #324

## Why

Issue #324 (from dan-petty/devops-cli#10300): the alert `BackupRestoreTestStale` fires for namespace `danielpetty-com-pixelfed`. Pull request #321 added the restore tests with a Role and a RoleBinding, and Argo CD refuses both: "resource rbac.authorization.k8s.io:Role is not permitted in project danielpetty-com". The chart `service-tenant` of dan-petty/infra forbids Role and RoleBinding in `extraKinds` on purpose (`templates/guards.yaml`). So Argo CD cannot sync the restore tests, and the CronJobs do not exist.

## What Changes

- Remove the Role and the RoleBinding from `k8s/backup/restore-test/database-cronjob.yaml`. The ServiceAccounts, CronJobs and NetworkPolicies stay.
- Add a rule to `policy/restore_test.rego` that fails the render for a Role or a RoleBinding, with unit tests.
- Document in `README.md` that the admin side holds the RBAC of the database test.
- The admin side adds the Role and the RoleBinding in dan-petty/homelab (`k8s/backup/restore-test/`), in a separate pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pixelfed-backup`: the render holds no Role or RoleBinding.

## Impact

- The volume test calls no Kubernetes API (`automountServiceAccountToken: false`), so it needs no change.
- The database test calls the API (creates a Cluster and a pod). It fails with 403 until the admin side grants the Role.
- No change to the chart guard or to `extraKinds`.

## Acceptance Criteria

- `kustomize build k8s` holds no Role and no RoleBinding.
- `make k8s-policy` fails for a render with a Role or a RoleBinding.

## Feasibility

- dan-petty/homelab already holds a Role, a RoleBinding and a ServiceAccount for each restore test it owns (`k8s/backup/restore-test/database-cronjobs.yaml`). The same place takes the objects of this namespace.

## Existing Tool Considered

None needed: the change removes objects and adds one policy rule of 5 lines to an existing Rego file.

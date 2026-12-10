## ADDED Requirements

### Requirement: The K8up pods wait for the object store
`PodConfig` `pixelfed-backup` SHALL give each K8up pod the init container `wait-for-object-store`, which waits for TCP 8333 of `seaweedfs-s3.object-store.svc.cluster.local` with a limit of 300 s. The init container SHALL run as the user of the pod with no privilege escalation, a read-only root filesystem and all capabilities dropped.

#### Scenario: The render of the tree passes the policy
- **WHEN** `make k8s-policy` runs on the tree
- **THEN** it exits 0, and the same target fails on `PodConfig` `danielpetty-com-pixelfed/pixelfed-backup` when its init container is removed

#### Scenario: A K8up pod reaches the store at its first start
- **WHEN** a one-off K8up `Backup` runs after the sync with the backend and the `podConfigRef` of Schedule `pixelfed-storage`
- **THEN** `kubectl -n danielpetty-com-pixelfed get pods -l k8upjob=true` shows the init container `wait-for-object-store` and `restartCount` 0 for each new pod

### Requirement: A policy check keeps the wait of the K8up pods
`make k8s-policy` SHALL fail when a K8up `PodConfig` of the render of `k8s/` sets no init container, when a job of a K8up `Schedule` reads no `PodConfig`, or when a one-off K8up job reads no `PodConfig`. The CI workflow MUST run it for each pull request.

#### Scenario: The policy refuses a K8up pod with no wait
- **WHEN** `conftest verify -p policy` runs the unit tests of `policy/backup_test.rego`
- **THEN** a `PodConfig` with no init container, an empty or null init container list or no template, a `Schedule` job with no `podConfigRef` and a one-off `Backup` with no `podConfigRef` each get a deny, and a `PodConfig` with an init container gets none

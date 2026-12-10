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
`make k8s-policy` SHALL read the render of `k8s/` as one input. It SHALL fail when a K8up `PodConfig` sets no init container `wait-for-object-store`. It SHALL also fail when a `Schedule` job or a one-off K8up job reads no `PodConfig` of the render in its namespace. The CI workflow MUST run the target for each pull request.

#### Scenario: The policy refuses a K8up pod with no wait
- **WHEN** `conftest verify -p policy` runs the unit tests of `policy/backup_test.rego`
- **THEN** a `PodConfig` with no init container list, an empty or null list, no template or only another init container gets a deny, and a `PodConfig` with the init container `wait-for-object-store` gets none

#### Scenario: The policy refuses a K8up job with no PodConfig
- **WHEN** the same unit tests run
- **THEN** a `Schedule` job and a one-off `Backup` get a deny when they read no `podConfigRef`, or when their reference names a `PodConfig` that is missing or in another namespace
- **AND** a job `podConfigRef` with an empty name gets a deny under a valid `Schedule` reference, and a job with a null `podConfigRef` reads the reference of the `Schedule`

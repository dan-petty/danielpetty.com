# Proposal: #252

## Why

Issue #252: the first start of each K8up backup, check and prune pod of namespace `danielpetty-com-pixelfed` fails. The K8up container runs restic `init` against TCP 8333 of `seaweedfs-s3.object-store.svc.cluster.local` in the first second of the pod. kube-router admits a new pod as a source of the S3 rule of the object store only at its next policy sync, so the node of the S3 pod refuses the connection. restic stops on the first refusal, and the container exits with `Error`. The second start of the container completes the job, so no alert fires, but each run adds a restart and an `Error` reason that can hide a real backup failure. dan-petty/homelab#1205 has the analysis for all five K8up namespaces. This change covers the PodConfig of this repository.

## What Changes

- In `k8s/pixelfed/backup.yaml`, give `PodConfig` `pixelfed-backup` the init container `wait-for-object-store`. It uses the pinned busybox image of the other init containers of this repository, runs `nc -z -w 3` on `seaweedfs-s3.object-store.svc.cluster.local:8333` each second, and exits 1 after 300 s. It runs as user 33 of the pod with no privilege escalation, a read-only root filesystem and all capabilities dropped.
- Add the Rego policy `policy/backup.rego` (package `backup`) and its unit tests `policy/backup_test.rego`. The policy fails when a K8up `PodConfig` sets no init container `wait-for-object-store`. It also fails when a job of a K8up `Schedule`, or a one-off K8up job, reads no `PodConfig` or names a `PodConfig` that the render does not hold in its namespace.
- Add the target `k8s-policy` to `Makefile`: `conftest fmt --check`, `conftest verify` and `conftest test --combine` of `kustomize build k8s` as one input. Add `k8s-policy` to the input `check-targets` of the job `validate-k8s` in `.github/workflows/ci.yml`, so the job Repository checks runs it for each pull request.
- In `README.md`, add the wait to section "Backup and Restore", the target to the runbook table, and the check to section "CI Checks".
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pixelfed-backup`: adds the requirement that each K8up pod waits for the object store, and the check that keeps the wait.

## Impact

- Each K8up pod of the namespace starts one more container. It waits at most a few seconds when the policy sync is late, and it ends at once when the pod is already admitted.
- When the object store is down for more than 300 s, the init container exits 1 and the kubelet starts it again. The K8up Job then fails as it does now when restic cannot reach the store.
- The job Repository checks of each pull request renders `k8s/` one more time. The render fetches the remote components of dan-petty/infra and takes about 1 min.
- Issue #33 adds a K8up backup of `events.db`. `make k8s-policy` makes its PodConfig set the init container `wait-for-object-store` too.

## Acceptance Criteria

- Each K8up pod of `PodConfig` `pixelfed-backup` starts with an init container that waits for TCP 8333 of `seaweedfs-s3.object-store.svc.cluster.local`, with a limit of 300 s.
- A check of the render of `k8s` fails when a K8up `PodConfig` sets no init container, or when a K8up job can start with no `PodConfig`. The CI workflow runs the check for each pull request.
- Test after the sync: one one-off K8up `Backup` run in namespace `danielpetty-com-pixelfed`, with the backend and the `podConfigRef` of Schedule `pixelfed-storage`. The command `kubectl -n danielpetty-com-pixelfed get pods -l k8upjob=true -o jsonpath='{range .items[*]}{.spec.initContainers[0].name} {.status.containerStatuses[0].restartCount}{"\n"}{end}'` prints `wait-for-object-store 0` for each new pod.
- Live check, LogQL over the first 7 d after the change is live (the window includes one Sunday prune and check): `sum(count_over_time({namespace="danielpetty-com-pixelfed"} |= "unable to start k8up" [7d]))` returns no result. Pass value: 0. Before the fix: 7.
- Live check, PromQL after the sync: `count(kube_pod_container_status_last_terminated_reason{namespace="danielpetty-com-pixelfed", reason="Error", container=~"backup|prune|check"} and on (namespace, pod) (kube_pod_start_time > <unix time of the sync>))` returns no result.

## Feasibility

- Source of K8up v2.16.1: `operator/job/job.go` merges the pod spec of the PodConfig into the pod of each Job with `mergo.Merge(..., mergo.WithOverride)`, and K8up sets no init container of its own. `operator/schedulecontroller/handler.go:76-114` gives each job of a Schedule its own `podConfigRef` when it is not null, else the one of the Schedule. `api/v1/podconfig_types.go:46-55`: `NewPodConfig` returns no object and no error when the `PodConfig` does not exist, so the pod starts with no init container.
- Live cluster on 2026-12-10: the 6 K8up pods of the namespace (4 backups, 1 check, 1 prune) have no init container, `restartCount` 1 and the last reason `Error`. The backup of 2026-12-10T03:00Z failed its first start too. The namespace has the label `backup-client: "true"`, and Pod Security `enforce: baseline`, `warn: restricted`.
- `kubectl apply --dry-run=server` of the rendered PodConfig prints `podconfig.k8up.io/pixelfed-backup configured (server dry run)`, so the CRD of the cluster accepts `spec.template.spec.initContainers`.
- A sandbox start of the pinned busybox image as user 33 with a read-only root filesystem runs the script of the render: with no listener it prints `waiting for seaweedfs-s3.object-store.svc.cluster.local:8333` each second, and with a listener it exits 0.
- dan-petty/homelab runs the same init container in `k8s/monitoring/pyroscope-values.yaml` for the same cause.

## Existing Tool Considered

- conftest (Open Policy Agent) checks the render. It is in the devtools image of the job Repository checks, and dan-petty/homelab uses it for the same kind of check. The policy is 100 lines of Rego.
- The wait uses the Kubernetes init container and the `nc` applet of busybox, as the other init containers of this repository and of dan-petty/homelab do.
- The change deletes no internal code.

# Tasks

## 1. Check that each K8up pod waits for the object store

Kind: behavior. Reads: `k8s/pixelfed/backup.yaml`. Changes: `policy/backup_test.rego`, `policy/backup.rego`, `Makefile`, `.github/workflows/ci.yml`.

- [x] 1.1 Write the unit tests of package `backup` in `policy/backup_test.rego`: a `PodConfig` with no init container, an empty or null list or no template, a `Schedule` job and a one-off `Backup` with no `podConfigRef` each get a deny; a `PodConfig` with an init container, a `Schedule` with a `podConfigRef`, an object of another group and an object with no `apiVersion` get none. Before `policy/backup.rego` exists, 7 of the 13 tests fail.
  - Verification: `$ conftest verify -p policy`
- [x] 1.2 Write the deny rules of `policy/backup.rego`.
  - Verification: `$ conftest fmt --check policy`
- [x] 1.3 Add the target `k8s-policy` to `Makefile`, and the line `k8s-policy 4` to the input `check-targets` of the job `validate-k8s` in `.github/workflows/ci.yml`. Before task 2.1, the target fails with `PodConfig danielpetty-com-pixelfed/pixelfed-backup sets no init container`.
  - Verification: `$ grep -c 'k8s-policy' .github/workflows/ci.yml` prints 1

## 2. Wait for the object store in the K8up pods

Kind: manifests. Changes: `k8s/pixelfed/backup.yaml`.

- [x] 2.1 Give `PodConfig` `pixelfed-backup` the init container `wait-for-object-store`: the busybox pin of this repository, `nc -z -w 3` on `seaweedfs-s3.object-store.svc.cluster.local:8333` each second, a limit of 300 s, no privilege escalation, a read-only root filesystem and all capabilities dropped.
  - Verification: `$ make k8s-policy` exits 0 with 0 failures
- [x] 2.2 Start the init container in a sandbox. Take its `command` from `kustomize build k8s`, and run it in the pinned busybox image with `podman run --user 33:33 --read-only --cap-drop ALL --add-host seaweedfs-s3.object-store.svc.cluster.local:127.0.0.1`. With no listener, it prints `waiting for seaweedfs-s3.object-store.svc.cluster.local:8333` each second. With `nc -l -p 8333` in the same container, it exits 0.
  - Verification: an agent runs the two `podman run` commands above and compares the output.
- [x] 2.3 Validate the render with the checks of the CI job Validate K8s, and ask the live API server to accept the new PodConfig with no change.
  - Verification: `KUSTOMIZE_ROOTS=$'k8s\nk8s/pixelfed' TRIVY_IGNORE_FILE=.trivyignore.yaml scripts/k8s-validate.sh <step>` of dan-petty/github-workflows v0.11.1 exits 0 for the steps `render`, `kubeconform`, `kube-linter` and `trivy`, and `kubectl apply --dry-run=server -f <the rendered PodConfig>` prints `podconfig.k8up.io/pixelfed-backup configured (server dry run)`

## 3. Document the wait and the check

Kind: documents. Changes: `README.md`.

- [x] 3.1 Add the wait to section "Backup and Restore" of `README.md`, the target to the table of section "Operational Runbook", and the check to section "CI Checks".
  - Verification: `$ grep -c 'k8s-policy' README.md` prints 3

## Workflow follow-up

- After the merge and the Argo CD sync of `k8s/`, an agent runs one one-off K8up `Backup` in namespace `danielpetty-com-pixelfed`, with the backend and the `podConfigRef` of Schedule `pixelfed-storage`. The command `kubectl -n danielpetty-com-pixelfed get pods -l k8upjob=true -o jsonpath='{range .items[*]}{.spec.initContainers[0].name} {.status.containerStatuses[0].restartCount}{"\n"}{end}'` prints `wait-for-object-store 0` for each new pod. The agent then deletes its own `Backup` object. After 1 failed retry, the agent stops and comments the evidence on #252. A second agent in a separate session compares the result with the acceptance criteria in one comment.
- 7 d after the sync (the window includes one Sunday prune and check), an agent runs the LogQL query `sum(count_over_time({namespace="danielpetty-com-pixelfed"} |= "unable to start k8up" [7d]))` (pass: no result) and the PromQL query `count(kube_pod_container_status_last_terminated_reason{namespace="danielpetty-com-pixelfed", reason="Error", container=~"backup|prune|check"} and on (namespace, pod) (kube_pod_start_time > <unix time of the sync>))` (pass: no result), and comments both results on #252 and on dan-petty/homelab#1205.
- Pending a person: the merge of the pull request (outside homelab).

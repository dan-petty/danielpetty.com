# Tasks

## 1. Pin the Pixelfed database image to its data major

Kind: manifests. Reads: `k8s/pixelfed/cluster.yaml`. Changes: `k8s/pixelfed/cluster.yaml`, `.github/renovate.json`.

- [x] 1.1 In `k8s/pixelfed/cluster.yaml`, set `imageName` to `ghcr.io/cloudnative-pg/postgresql:17.11@sha256:70664ebcfa1100361b5bdc28bbf06fdbe08db2dc4ad7bd14de33c5e05fe8ea8e`.
  - Verification: `$ kubectl kustomize k8s | grep -c "postgresql:17.11@sha256:70664ebcfa1100361b5bdc28bbf06fdbe08db2dc4ad7bd14de33c5e05fe8ea8e"` prints 1
- [x] 1.2 In `.github/renovate.json`, add a package rule that disables the major updates of `ghcr.io/cloudnative-pg/postgresql`.
  - Verification: `$ python3 -c "import json; json.load(open('.github/renovate.json'))"` passes

## 2. Recreate the event-stream pod on update

Kind: manifests. Reads: `k8s/event-stream/deployment.yaml`. Changes: `k8s/event-stream/deployment.yaml`.

- [x] 2.1 In `k8s/event-stream/deployment.yaml`, set `strategy.type` to `Recreate` and remove `rollingUpdate`.
  - Verification: `$ kubectl kustomize k8s/event-stream | grep -c "type: Recreate"` prints 1

## Workflow follow-up

- An agent checks the live result after the merge: `kubectl get cluster pixelfed-db -n danielpetty-com-pixelfed` shows `Cluster in healthy state` within 10 minutes of the Argo CD sync, and `kubectl get application danielpetty-com -n argocd` shows `Healthy` after the next `event-stream` update. After 1 failed retry, the agent stops and comments the evidence on #201. A second agent in a separate session compares the result with the criteria in one comment.
- The upgrade of `pixelfed-db` to PostgreSQL 18 starts only after #34 gives a tested backup. It needs its own item.

## Criteria

- Group 1: `pixelfed-db-1` starts on the image that wrote the data, and the cluster reports a healthy state with no data change.
- Group 1: Renovate opens no major update for `ghcr.io/cloudnative-pg/postgresql`.
- Group 2: An `event-stream` update ends with one Ready pod and no `FailedAttachVolume` wait.

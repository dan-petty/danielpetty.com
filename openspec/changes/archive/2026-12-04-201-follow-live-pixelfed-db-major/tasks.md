# Tasks

## 1. Pin the Pixelfed database image to the live major

Kind: manifests. Reads: `k8s/pixelfed/cluster.yaml`. Changes: `k8s/pixelfed/cluster.yaml`.

- [x] 1.1 In `k8s/pixelfed/cluster.yaml`, set `imageName` to `ghcr.io/cloudnative-pg/postgresql:18.6@sha256:899d3ed526b659d77935dde0e6bf2d69dbbf17d3d8c6486ca8cfd04bd3c18533`.
  - Verification: `$ grep -c "postgresql:18.6@sha256:899d3ed526b659d77935dde0e6bf2d69dbbf17d3d8c6486ca8cfd04bd3c18533" k8s/pixelfed/cluster.yaml` prints 1

## Workflow follow-up

- An agent checks the live result after the merge: `kubectl get cluster pixelfed-db -n danielpetty-com-pixelfed` shows `Cluster in healthy state`, and `kubectl get app danielpetty-com -n argocd` shows Synced, within 10 minutes of the Argo CD sync. After 1 failed retry, the agent stops and comments the evidence on #201. A second agent in a separate session compares the result with the criteria in one comment.
- The claim `pixelfed-db-copy-20261204` stays until #34 gives a tested backup. An agent removes it then, after a second agent confirms the backup restores.

## Criteria

- Group 1: git and the live Cluster name the same image, and Argo CD reports Synced and Healthy.

# Tasks

## 1. Run two database instances on two nodes

Kind: other. Reads: `k8s/pixelfed/cluster.yaml`. Changes: `k8s/pixelfed/cluster.yaml`.

- [x] 1.1 Set `instances: 2`, `primaryUpdateMethod: switchover`, `podAntiAffinityType: required` and `topologyKey: kubernetes.io/hostname`. Keep the node affinity and `storageClass: local-path-retain`.
  - Verification: `$ kustomize build k8s/pixelfed` shows the values

## 2. Let the database instances reach each other

Kind: other. Reads: `k8s/pixelfed/networkpolicy.yaml`. Changes: `k8s/pixelfed/networkpolicy.yaml`.

- [x] 2.1 Add the ingress rule for TCP 5432 and TCP 8000 to `pixelfed-db`, and add the policy `pixelfed-db-replication-egress`. Leave `pixelfed-db-api-egress` as it is.
  - Verification: `$ make k8s-policy` passes, and `kubectl apply --dry-run=server` accepts the Cluster and the policies

## 3. Describe the two instances

Kind: other. Reads: `ARCHITECTURE.md`, the two manifests. Changes: `ARCHITECTURE.md`.

- [x] 3.1 State the two instances, their placement, the policies, the limits and the check of a switchover in the PostgreSQL section.
  - Verification: `$ grep -n 'two instances' ARCHITECTURE.md` prints the line that names `pixelfed-db`

## Workflow follow-up

- Pending a person: the merge of the pull request.
- Pending an agent: within 30 minutes after the merge, run the scenarios "Two ready instances on two nodes" and "Move of the primary" of the spec, with at most 1 retry, and post the output on #109. If the retry fails, stop and post the evidence. A second agent in a separate session compares the output with the scenarios in one comment.

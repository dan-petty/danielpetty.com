## Purpose
The CloudNativePG Cluster that holds the Pixelfed database on the k3s homelab: how many instances run, where they land, how the instances reach each other, and how an agent proves that a switchover keeps Pixelfed up.

## ADDED Requirements

### Requirement: Two instances on two nodes with retained local storage
The CloudNativePG Cluster `pixelfed-db` SHALL set `spec.instances` to `2`, SHALL keep `spec.storage.storageClass` as `local-path-retain`, SHALL keep the required node affinity that excludes the nodes with `node-role.kubernetes.io/control-plane`, and SHALL require a pod anti-affinity on `kubernetes.io/hostname`, so the two instances run on two nodes.

#### Scenario: Render of the database cluster
- **WHEN** An agent runs `kubectl kustomize k8s/pixelfed` on a checkout with a network
- **THEN** The command exits 0 and the render shows the `pixelfed-db` Cluster with `instances: 2`, `storageClass: local-path-retain`, the node affinity that excludes the control-plane role, and a required pod anti-affinity on `kubernetes.io/hostname`

#### Scenario: Two ready instances on two nodes
- **WHEN** An agent runs `kubectl -n danielpetty-com-pixelfed get clusters.postgresql.cnpg.io pixelfed-db` and `kubectl -n danielpetty-com-pixelfed get pods -l cnpg.io/cluster=pixelfed-db -o wide` after the merge
- **THEN** The Cluster reports `2` ready instances, and two pods are Running with READY `1/1` on two different nodes

### Requirement: The instances reach each other
The `pixelfed-db` NetworkPolicy SHALL list `Ingress` and `Egress` in `policyTypes`, SHALL admit the pods with `cnpg.io/cluster: pixelfed-db` on TCP `5432` and TCP `8000`, and SHALL allow those pods egress on TCP `5432` and TCP `8000` to the same pods, so a replica joins and streams from the primary; the `pixelfed-db-api-egress` NetworkPolicy SHALL keep the egress on TCP `6443` to the API server.

#### Scenario: Render of the database policies
- **WHEN** An agent runs `kubectl kustomize k8s/pixelfed` on a checkout with a network
- **THEN** The `pixelfed-db` policy lists `Ingress` and `Egress` in `policyTypes` with an ingress rule and an egress rule that select the pods of the cluster on TCP `5432` and TCP `8000`, and the `pixelfed-db-api-egress` policy keeps its TCP `6443` rule

#### Scenario: The live policies admit the replica
- **WHEN** An agent runs `kubectl -n danielpetty-com-pixelfed get networkpolicy pixelfed-db -o yaml` and `kubectl -n danielpetty-com-pixelfed get clusters.postgresql.cnpg.io pixelfed-db` after the merge
- **THEN** The live policy lists `Ingress` and `Egress` in `policyTypes` and holds both rules on TCP `5432` and TCP `8000`, and the Cluster reports `2` ready instances

### Requirement: A switchover keeps Pixelfed up
An agent MUST run a controlled switchover of `pixelfed-db` after the merge, with at most 1 retry, and a second agent in a separate session MUST compare the result with the scenario in one comment. The host MUST keep answering while the primary moves to the replica.

#### Scenario: Switchover of the primary
- **WHEN** An agent runs `kubectl cnpg switchover pixelfed-db -n danielpetty-com-pixelfed` and then `curl -s -o /dev/null -w '%{http_code}' https://pixelfed-danielpetty-com.example.com/api/service/health-check`
- **THEN** The switchover reports success, the Cluster reports `2` ready instances, and the health check prints `200`

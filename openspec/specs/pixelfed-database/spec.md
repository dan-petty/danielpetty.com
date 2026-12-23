# pixelfed-database Specification

## Purpose

The CloudNativePG Cluster that holds the Pixelfed database: how many instances run, where they run, how they reach each other, and how the primary moves to the other instance.

## Requirements

### Requirement: Two instances on two nodes with retained local storage
The Cluster `pixelfed-db` SHALL set `spec.instances` to `2`, `spec.storage.storageClass` to `local-path-retain`, `spec.affinity.podAntiAffinityType` to `required` and `spec.affinity.topologyKey` to `kubernetes.io/hostname`. It SHALL have a required node affinity that excludes the nodes with `node-role.kubernetes.io/control-plane`.

#### Scenario: Render of the database cluster
- **WHEN** an agent runs `kustomize build k8s/pixelfed`
- **THEN** the command exits 0, and the Cluster `pixelfed-db` shows `instances: 2`, `storageClass: local-path-retain`, `podAntiAffinityType: required`, `topologyKey: kubernetes.io/hostname` and the node affinity with `operator: DoesNotExist`

#### Scenario: Two ready instances on two nodes
- **WHEN** an agent runs `kubectl -n danielpetty-com-pixelfed get clusters.postgresql.cnpg.io pixelfed-db` and `kubectl -n danielpetty-com-pixelfed get pods -l cnpg.io/cluster=pixelfed-db -o wide` after the sync
- **THEN** the Cluster reports 2 ready instances, and the two pods are ready on two nodes without the control-plane role

### Requirement: The instances reach each other
NetworkPolicy `pixelfed-db` SHALL admit the pods with `cnpg.io/cluster: pixelfed-db` on TCP 5432 and TCP 8000. NetworkPolicy `pixelfed-db-replication-egress` SHALL allow these pods egress to the same pods on the same ports. No NetworkPolicy of the database SHALL have the type `Ingress` and an egress rule. `pixelfed-db-api-egress` SHALL allow TCP 6443.

#### Scenario: The API server accepts the policies
- **WHEN** an agent runs `kubectl apply --dry-run=server` with the Cluster and the NetworkPolicies of `kustomize build k8s/pixelfed`
- **THEN** the API server accepts each object

### Requirement: The primary moves to the other instance
The Cluster `pixelfed-db` SHALL set `spec.primaryUpdateMethod` to `switchover`. Pixelfed SHALL read the database after a move of the primary.

#### Scenario: Move of the primary
- **WHEN** an agent runs `kubectl cnpg promote pixelfed-db <instance> -n danielpetty-com-pixelfed` with the ready replica as `<instance>`, waits until the Cluster shows it as the primary, and requests `https://pixelfed-danielpetty-com.example.com/<random-name>` with a name that no user has
- **THEN** the Cluster reports 2 ready instances again within 5 minutes, and the answer of Pixelfed is 404 and not a 5xx status

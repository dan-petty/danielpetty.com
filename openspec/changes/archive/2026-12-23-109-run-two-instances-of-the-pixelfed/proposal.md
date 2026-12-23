# Proposal

## Why

The CloudNativePG Cluster `pixelfed-db` runs one database instance, so a failure of its node removes the database of Pixelfed (#109). Two instances on two nodes keep a second copy of the data, and the primary can move to the other node. Part of dan-petty/homelab#399.

## What Changes

- Set `spec.instances: 2` and `spec.primaryUpdateMethod: switchover` in `k8s/pixelfed/cluster.yaml`, and add `podAntiAffinityType: required` with `topologyKey: kubernetes.io/hostname` beside the required node affinity. The class stays `local-path-retain`.
- Add an ingress rule to NetworkPolicy `pixelfed-db` in `k8s/pixelfed/networkpolicy.yaml`: TCP 5432 and TCP 8000 from the pods with `cnpg.io/cluster: pixelfed-db`.
- Add the egress NetworkPolicy `pixelfed-db-replication-egress` for the same pods and the same ports.
- Describe the two instances, the policies, the limits and the check of a switchover in `ARCHITECTURE.md`, and correct the PostgreSQL major of the hosted database from 17 to 18.
- The change fits one pull request.

## Capabilities

### New Capabilities

- `pixelfed-database`: two instances on two nodes, the network rules between them, and the move of the primary

### Modified Capabilities

None.

## Impact

- Code: `k8s/pixelfed/cluster.yaml`, `k8s/pixelfed/networkpolicy.yaml`
- Documents: `ARCHITECTURE.md`
- Cluster: Argo CD follows `main`, so the merge starts the change. The operator makes the replica, moves the primary to it, and then makes the pod of the old primary again, because the anti-affinity changes the pod spec.

## Feasibility

**Premise verdict:** holds, with three corrections of the first plan.

- `k8s/pixelfed/cluster.yaml` has `instances: 1`, and the live Cluster has 1 ready instance. Four Ready nodes do not have the control-plane role and have no taint.
- The API server accepts the Cluster and the four policies of the database with `kubectl apply --dry-run=server` (CloudNativePG 1.31.0).
- The first plan put `Egress` and an egress rule in the policy `pixelfed-db`. The cluster denies that form: ValidatingAdmissionPolicy `networkpolicy-egress-alone` answers "A NetworkPolicy may not declare egress rules with the Ingress policy type". The policy controller skips the ingress rules of such a policy for traffic that an egress rule allows. The rule is newer than the first plan.
- The first plan ran `kubectl cnpg switchover`. The plugin of CloudNativePG 1.31.0 has no such command. The command is `kubectl cnpg promote`.
- The first plan proved the document with `devops ci docs`, which checks no file of this repository and no longer exists. That check stopped the first run.
- The path `/api/service/health-check` answers a fixed text and reads no database, so it does not prove that Pixelfed works after a switchover. A profile path with a name that is not in the cache reads the database.
- The policy `default-deny-egress` of the namespace gives each pod DNS (UDP and TCP 53 to CoreDNS), so the replica can resolve the Service `pixelfed-db-rw`. The policies `pixelfed-db-api-egress` (6443) and `pixelfed-db-backup-egress` (8333) select the pods by the cluster label, so they apply to each instance.
- The database pods do not have the label `app.kubernetes.io/part-of: pixelfed`, so no rule of the base tree lets a replica reach the primary.
- The operator reaches TCP 8000 of each pod with a cluster label, and its ingress rule and the rule of the metrics (9187) select all instances.
- The new pod joins with `pg_basebackup` after it waits for the primary, so a refused first connection does not stop the join.

## Existing Tool Considered

CloudNativePG (https://github.com/cloudnative-pg/cloudnative-pg), Apache-2.0 and maintained, runs the Cluster. Its Cluster API gives the instances, the anti-affinity, the replication and the switchover. The change builds no code and deletes no code.

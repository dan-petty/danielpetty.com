# Design

## Decisions

- **Two instances with a required pod anti-affinity on `kubernetes.io/hostname`.** The operator makes the anti-affinity from `podAntiAffinityType` and `topologyKey`. The required node affinity keeps the instances off the control-plane node.
- **`primaryUpdateMethod: switchover`.** The change of the anti-affinity changes the pod spec, so the operator must make the pod of the primary again. With `switchover`, it moves the primary to the replica first, and it waits until the replica streams. The two other clusters of the homelab with two instances use the same value.
- **Keep `local-path-retain`.** Each instance has its own volume, and the replica streams the data.
- **One ingress rule and one egress policy.** The ingress rule goes in `pixelfed-db`. The egress rule goes in `pixelfed-db-replication-egress`, because the cluster refuses a policy with the type `Ingress` and an egress rule. The policies of a pod add up.
- **TCP 8000 between the instances.** A primary that loses the API server asks the other instances on TCP 8000. If one does not answer, the primary stops itself ("Primary Isolation" in the document of the instance manager, CloudNativePG 1.31). Without the rule, each failure of the control plane would stop the database.
- **Prove the switchover with a path that reads the database.** The health check of Pixelfed reads none.

## Rejected alternatives

- **`Egress` in the policy `pixelfed-db`.** The API server denies it (`networkpolicy-egress-alone`), and the Argo CD sync would fail.
- **The default `primaryUpdateMethod: restart`.** The operator deletes the pod of the primary and does not use the replica. The live Cluster holds `smartShutdownTimeout: 180`, so PostgreSQL can refuse new connections for up to 3 minutes before it stops.
- **A preferred pod anti-affinity.** The scheduler can then put the two instances on one node.
- **A replicated storage class.** The database already copies its data. A second copy of each volume adds disk use and no protection.
- **Synchronous replication.** Each commit then waits for the other node, and with `dataDurability: required` the writes stop while one instance is down. The item asks for a second copy and a switchover, not for zero data loss.

## Security

The change opens TCP 5432 and TCP 8000 between the pods with `cnpg.io/cluster: pixelfed-db` in one namespace. It admits no other namespace and no other pod. PostgreSQL asks a replica for a client certificate of the operator.

## Risks

- The sync moves the primary one time. Open database connections end, and requests can fail for some seconds.
- The replication is asynchronous, so a failure of the primary node can lose the last transactions.
- While one instance is down, the other keeps the WAL for it. `local-path-retain` enforces no size limit, so a long failure fills the disk of the node. Alert `LocalPathNodeDiskHigh` of the homelab warns at 85 %.

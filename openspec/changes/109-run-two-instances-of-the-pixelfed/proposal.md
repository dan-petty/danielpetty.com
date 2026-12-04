# Proposal

## Why

The CloudNativePG cluster `pixelfed-db` runs one database instance, so a failure of its node removes Pixelfed's database (#109). Two instances on two nodes keep a copy of the data, and a controlled switchover moves the primary with no outage. Part of dan-petty/homelab#399, for the target classes of dan-petty/homelab#390.

## What Changes

- Set `spec.instances` to `2` in `k8s/pixelfed/cluster.yaml`, keep `spec.storage.storageClass` as `local-path-retain`, and add a required pod anti-affinity on `kubernetes.io/hostname` beside the required node affinity that excludes control-plane nodes.
- Add `Egress` to `policyTypes` of the `pixelfed-db` NetworkPolicy in `k8s/pixelfed/networkpolicy.yaml`, with an ingress rule and an egress rule on TCP `5432` and TCP `8000` between the pods with `cnpg.io/cluster: pixelfed-db`, so a replica joins and streams from the primary.
- Leave the `pixelfed-db-api-egress` policy with its TCP `6443` rule, so the database pods keep their access to the API server.
- State the two instances, their placement on two nodes, the retained class, the two port rules and the switchover check in `ARCHITECTURE.md`.
- Run `kubectl cnpg switchover pixelfed-db -n danielpetty-com-pixelfed` and the health check `curl -s -o /dev/null -w '%{http_code}' https://pixelfed-danielpetty-com.example.com/api/service/health-check` as the last two steps of the check of group 1, which an agent runs, so the switchover criterion has a task.
- Add the capability `pixelfed-database` with the render checks and the live checks that prove two ready instances on two nodes and a switchover that keeps the host up.
- The change fits one pull request.

## Capabilities

### New Capabilities

- `pixelfed-database`: Two instances on two nodes with retained local storage, The instances reach each other, A switchover keeps Pixelfed up

### Modified Capabilities

None.

## Impact

- Code: `k8s/pixelfed/cluster.yaml`, `k8s/pixelfed/networkpolicy.yaml`
- Documents: `ARCHITECTURE.md`

## Feasibility

- The probe of the cited manifest answers, word for word: The path `k8s/pixelfed/cluster.yaml` is a file of the staging commit. The probe of the cited field answers, word for word: The path `spec.instances` is no file of the staging commit. No commit deleted or renamed either, so the issue cites a manifest that the commit holds and fields inside it.
- `read_file k8s/pixelfed/cluster.yaml` shows one instance at `k8s/pixelfed/cluster.yaml:11:instances: 1`, the retained class at `k8s/pixelfed/cluster.yaml:14:storageClass: local-path-retain` and the required node affinity at `k8s/pixelfed/cluster.yaml:26:key: node-role.kubernetes.io/control-plane`, so the premise of the issue holds at the staged commit: one instance, on one node.
- The number of schedulable nodes is not checked, because this run reaches no cluster. Step 1 of group 1 counts the nodes with `kubectl get nodes -l '!node-role.kubernetes.io/control-plane'` and stops when fewer than two are Ready, because a required anti-affinity on the hostname leaves the second instance Pending.
- This run cannot read the CloudNativePG schema: `research_lookup` for the affinity fields answered `The page fetch limit for this item is reached.`, and `search_code postgresql.cnpg.io` returns one hit, `k8s/pixelfed/cluster.yaml:1:apiVersion: postgresql.cnpg.io/v1`, so the tree holds no CRD. Group 1 therefore reads the installed schema with `kubectl get crd clusters.postgresql.cnpg.io -o yaml` before the edit and stops with the output on #109 when the required anti-affinity type or the topology key is absent; the plan writes no fallback manifest.
- `read_file k8s/pixelfed/networkpolicy.yaml` shows that a second instance could not stream at the base commit: the `pixelfed-db-api-egress` policy selects the database pods at `k8s/pixelfed/networkpolicy.yaml:106:cnpg.io/cluster: pixelfed-db`, lists `Egress`, and admits only `k8s/pixelfed/networkpolicy.yaml:115:port: 6443`, so every other egress of a database pod is denied; the `pixelfed-db` policy lists only `k8s/pixelfed/networkpolicy.yaml:13:- Ingress` and admits TCP `8000` only from the `cnpg-system` namespace at `k8s/pixelfed/networkpolicy.yaml:28:port: 8000`.
- `search_code cnpg.io/cluster` returns three hits, all in `k8s/pixelfed/networkpolicy.yaml` (lines 11, 81 and 106), so two policies select the database pods by that label and the plan changes the one at line 11 only; the count comes from that tool answer.
- The two new rules go in the `pixelfed-db` policy with `Egress` added to its `policyTypes`, and `pixelfed-db-api-egress` keeps TCP `6443`, because a pod selected by two egress policies gets the union of their rules.
- Whether the database pods carry `app.kubernetes.io/part-of: pixelfed`, which the ingress rule at `k8s/pixelfed/networkpolicy.yaml:18:app.kubernetes.io/part-of: pixelfed` matches, is not checked in this run; group 2 adds an explicit rule for the pods with `cnpg.io/cluster: pixelfed-db`, so the ingress on TCP `5432` and TCP `8000` does not rest on that label.
- `read_file k8s/pixelfed/kustomization.yaml` shows the two changed files in the render root at `k8s/pixelfed/kustomization.yaml:7:cluster.yaml` and `k8s/pixelfed/kustomization.yaml:8:networkpolicy.yaml`, and `read_file k8s/pixelfed/valkey/kustomization.yaml` shows a remote base at `k8s/pixelfed/valkey/kustomization.yaml:7:- https://github.com/dan-petty/infra//k8s/bases/valkey?ref=v0.24.3`, so `kubectl kustomize k8s/pixelfed` needs a checkout of the repository and a network.
- `read_file .github/workflows/ci.yml` shows that the render of this folder runs in a reusable workflow of another repository at `.github/workflows/ci.yml:17:uses: dan-petty/github-workflows/.github/workflows/k8s-validate.yml@39f92fb644e550f84a5797cce46a80a891231d4a` for the root `.github/workflows/ci.yml:21:k8s/pixelfed`, and `read_file Makefile` holds no target that renders the manifests, so this repository holds no local check of these files and each group proves its edit with a process.
- `read_file k8s/pixelfed/deployment.yaml` shows the health endpoint of the host at `k8s/pixelfed/deployment.yaml:141:path: /api/service/health-check` with the placeholder host at `k8s/pixelfed/deployment.yaml:145:value: pixelfed-danielpetty-com.example.com`, so the switchover proof uses that path and that host.
- `read_file ARCHITECTURE.md` shows the database section at `ARCHITECTURE.md:179:### PostgreSQL 17 on CloudNativePG` with its first sentence at `ARCHITECTURE.md:180:The hosted deployment runs PostgreSQL 17 on CloudNativePG for`, so group 3 edits that section and no other.
- Preconditions of each call the plan makes: `kubectl get nodes -l '!node-role.kubernetes.io/control-plane'`, `kubectl get crd clusters.postgresql.cnpg.io -o yaml`, `kubectl -n danielpetty-com-pixelfed get clusters.postgresql.cnpg.io pixelfed-db`, `kubectl -n danielpetty-com-pixelfed get pods -l cnpg.io/cluster=pixelfed-db -o wide`, `kubectl -n danielpetty-com-pixelfed get networkpolicy pixelfed-db -o yaml` and `kubectl cnpg switchover pixelfed-db -n danielpetty-com-pixelfed` need the `kubectl` client, a client of the cluster and a network to it; `curl` needs a network to the host; `kubectl kustomize k8s/pixelfed` needs a checkout of the repository and a network.
- Runner capability: `kubectl` is in the image and renders without a cluster, while the `cnpg` plugin of `kubectl` is `NOT_IN_RUNNER` and the standalone `kustomize` is `NOT_IN_RUNNER`; the job pod holds no cluster token and a read-only root, so no group runs these commands in the runner. The failure class of a check whose result differs from the plan is `test`.
- The first checks against the real system, in the order of the groups: `kubectl get nodes -l '!node-role.kubernetes.io/control-plane'` and `kubectl get crd clusters.postgresql.cnpg.io -o yaml` confirm the node count and the schema; `kubectl kustomize k8s/pixelfed` confirms the render of both edits; `kubectl -n danielpetty-com-pixelfed get clusters.postgresql.cnpg.io pixelfed-db` with the pod listing confirms two ready instances on two nodes; `kubectl cnpg switchover pixelfed-db -n danielpetty-com-pixelfed` with the `curl` health check confirms the switchover and the HTTP 200.
- The review finding on the switchover criterion holds, and this plan answers it: the check of group 1 now ends with `kubectl cnpg switchover pixelfed-db -n danielpetty-com-pixelfed`, the Cluster read and the health check, so a task delivers both acceptance criteria, and group 1 changes `k8s/pixelfed/cluster.yaml`, the manifest that the check needs.
- `find_issues pixelfed-db instances` lists only `#109 open`, and `read_issue 30` answers `closed (completed)`, so no open item overlaps this change and the dependencies list stays empty.

## Existing Tool Considered

CloudNativePG, the open, maintained operator that already owns the Cluster at `k8s/pixelfed/cluster.yaml:1:apiVersion: postgresql.cnpg.io/v1`. Its Cluster API takes `spec.instances`, the required pod anti-affinity through its affinity block, and a switchover through the `kubectl cnpg` plugin. The change builds no code and deletes no internal code.

## Dependencies

None.

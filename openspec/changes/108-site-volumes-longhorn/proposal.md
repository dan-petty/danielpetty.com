# Proposal

## Why

The claims `pixelfed-storage`, `pixelfed-valkey-data` and `event-stream-data` have `local-path` classes, so Pixelfed and the event stream run only on the node of their volumes, and the Valkey of Pixelfed runs on the control-plane node. A drain or a fault of that node stops the site (#108, part of dan-petty/homelab#399).

## What Changes

- `pixelfed-storage` names the class `longhorn` and the access mode `ReadWriteMany`: the web, horizon and scheduler pods, the setup Job and the gallery tiler all mount it, and a Longhorn `ReadWriteOnce` volume attaches to one node only (owner decision of 2026-11-27).
- `pixelfed-valkey-data` and `event-stream-data` name the class `longhorn`.
- Each pod that mounts one of these claims requires the label `node.longhorn.io/create-default-disk=true`, where the Longhorn CSI plugin runs.
- After the merge: `devops k8s volume move` copies each claim to its new volume and binds the claim name to it (`--storage-class longhorn`, and `--access-mode ReadWriteMany` for `pixelfed-storage`). The namespace `danielpetty-com` enforces Pod Security `restricted`, so the move of `event-stream-data` needs a window of `baseline` that the owner approves.

## Capabilities

### New Capabilities

- `site-storage`: the class and the access mode of the volumes of the site.

### Modified Capabilities

None.

## Impact

- Manifests: `k8s/pixelfed/pvc.yaml`, `k8s/pixelfed/deployment.yaml`, `k8s/pixelfed/job.yaml`, `k8s/pixelfed/gallery/cronjob.yaml`, `k8s/pixelfed/valkey/pvc-patch.yaml`, `k8s/pixelfed/valkey/deployment-patch.yaml`, `k8s/event-stream/pvc.yaml`, `k8s/event-stream/deployment.yaml`
- Live: a stop of each workload for its copy; the Valkey of Pixelfed waits Pending between the merge and its move, because its volume is on the control-plane node.

## Feasibility

- Read 2026-11-27: `pixelfed-storage` holds 50 MiB; its pods run on a storage node. devops-cli 0.229.4 holds `volume move --storage-class` and `--access-mode`; a live move of a claim of two Deployments to `longhorn` with `ReadWriteMany` passed, and the pods then ran on two storage nodes.
- `kubectl kustomize k8s` renders the three claims with the class `longhorn` (`pixelfed-storage` with `ReadWriteMany`) and the storage-node label in each workload that mounts them.

## Existing Tool Considered

`devops k8s volume move` (devops-cli) moves each claim and keeps its name.

## Dependencies

None.

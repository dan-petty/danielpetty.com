# Proposal

## Why

Issue #202: the Argo CD application `danielpetty-com` stays Degraded, because a rolling update of `event-stream` cannot detach its `ReadWriteOnce` volume from the old pod.

## What Changes

- In `k8s/event-stream/deployment.yaml`, set `strategy.type` to `Recreate` and remove `rollingUpdate`.
- Add the kube-linter annotation `ignore-check.kube-linter.io/no-rolling-update-strategy` with its reason, as `k8s/pixelfed/deployment.yaml` does for the scheduler.
- The change has no spec delta: it changes one manifest, and `kube-linter` and `kubectl kustomize` prove it. Set `skip_specs: true`.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Manifests: `k8s/event-stream/deployment.yaml`

## Feasibility

- Premise confirmed on the live cluster on 2026-12-04: `kubectl get pods -o wide` shows the old pod and the new pod on two nodes. The new pod has the event `FailedAttachVolume: Waiting for detach for volume ... Volume is already used by pod(s)`. The claim `event-stream-data` is `ReadWriteOnce`.
- `k8s/event-stream/deployment.yaml` sets `maxSurge: 1` and `maxUnavailable: 0`, so Kubernetes never stops the old pod before the new pod is Ready. The ReplicaSet list shows 9 revisions in 8 days, so each image update can hit this.
- The check `no-rolling-update-strategy` of kube-linter 0.8.3 fails on `Recreate` without the annotation. The annotation is the convention of this repository.

## Existing Tool Considered

The `Recreate` strategy of Kubernetes covers the need. The change builds no own code and deletes no internal code.

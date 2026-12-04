# Tasks

## 1. Recreate the event-stream pod on update

Kind: manifests. Reads: `k8s/event-stream/deployment.yaml`. Changes: `k8s/event-stream/deployment.yaml`.

- [x] 1.1 In `k8s/event-stream/deployment.yaml`, set `strategy.type` to `Recreate`, remove `rollingUpdate`, and add the kube-linter annotation for `no-rolling-update-strategy` with its reason.
  - Verification: `$ kubectl kustomize k8s/event-stream | grep -c "type: Recreate"` prints 1

## Workflow follow-up

- An agent checks the live result after the merge: `kubectl get application danielpetty-com -n argocd -o jsonpath='{.status.health.status}'` prints `Healthy` after the next `event-stream` update. After 1 failed retry, the agent stops and comments the evidence on #202. A second agent in a separate session compares the result with the criteria in one comment.

## Criteria

- Group 1: An `event-stream` update ends with one Ready pod and no `FailedAttachVolume` wait.

# Tasks

## 1. Raise Horizon liveness probe timeout

- [x] 1.1 Raise `livenessProbe.timeoutSeconds` to `15` and `livenessProbe.periodSeconds` to `30` on `pixelfed-horizon` in `k8s/pixelfed/deployment.yaml`.
  Verification: `$ make k8s-policy`

## 2. Archive the change

- [x] 2.1 Archive the change in the last commit of the pull request.
  Verification: `$ openspec validate --all --strict`

## Workflow follow-up

- Pending a person: merge the pull request after required CI checks pass.

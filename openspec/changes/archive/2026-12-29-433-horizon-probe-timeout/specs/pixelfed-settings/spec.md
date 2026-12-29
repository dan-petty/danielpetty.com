## ADDED Requirements

### Requirement: Horizon Liveness Probe Timeout
Deployment `pixelfed-horizon` in `k8s/pixelfed/deployment.yaml` SHALL configure `livenessProbe.timeoutSeconds: 15` and `livenessProbe.periodSeconds: 30` for `gosu www-data php artisan horizon:status`.

#### Scenario: Rendered Pixelfed manifest passes policy checks
- **WHEN** `make k8s-policy` runs on the repository
- **THEN** `kustomize build k8s` renders `timeoutSeconds: 15` and `periodSeconds: 30` on `pixelfed-horizon` and all policy checks exit 0

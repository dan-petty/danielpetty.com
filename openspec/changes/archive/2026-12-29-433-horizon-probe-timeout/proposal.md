# Proposal: #433

## Why

The `pixelfed-horizon` Deployment (`k8s/pixelfed/deployment.yaml`) runs `gosu www-data php artisan horizon:status` as its liveness probe with `timeoutSeconds: 5` (#433). Booting PHP and Laravel's artisan CLI under queue load periodically exceeds 5 seconds, triggering Kubernetes `Unhealthy` warning events (`command timed out ... timed out after 5s`).

## What Changes

- Raise `livenessProbe.timeoutSeconds` from `5` to `15` and `livenessProbe.periodSeconds` from `15` to `30` on `pixelfed-horizon` in `k8s/pixelfed/deployment.yaml`.

The change fits one pull request.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `pixelfed-settings`: give `pixelfed-horizon` liveness probe a 15-second timeout and 30-second period.

## Impact

- Eliminates spurious liveness probe timeout events while still detecting stuck Horizon workers within 90 seconds (3 × 30 s).
- Rollback reverts `k8s/pixelfed/deployment.yaml`.

## Feasibility

**Premise verdict:** holds

- Live Kubernetes events in namespace `danielpetty-com-pixelfed` on 2026-12-29 showed `Warning Unhealthy pod/pixelfed-horizon-... Liveness probe failed: command timed out: "gosu www-data php artisan horizon:status" timed out after 5s`.
- `k8s/pixelfed/deployment.yaml:395-406` sets `periodSeconds: 15` and `timeoutSeconds: 5`.

## Existing Tool Considered

Kubernetes `livenessProbe.timeoutSeconds` and `periodSeconds` cover the need. No application code is added or removed.

# Proposal: #151

## Why

The `KSV-0014` entry of `.trivyignore.yaml` expired on 2026-11-30 (#151), so the K8s check fails on each pull request that runs it.

## What Changes

- Set `expired_at: 2026-12-04` on the entry: 3 more days. Its statement permits steps of 3 days up to 2026-12-07.
- The change edits a scanner file only, so it has no spec delta. It fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

The manifests and the live pods do not change. #115 removes the cause before 2026-12-07.

## Feasibility

On 2026-12-01, with `scripts/k8s-validate.sh` of dan-petty/github-workflows at `7af4331`: `trivy` exits 1 with the old date and reports `KSV-0014` only, and exits 0 with the new date.

## Existing Tool Considered

The expiry field of the Trivy ignore file, in use. The change builds nothing and deletes no code.

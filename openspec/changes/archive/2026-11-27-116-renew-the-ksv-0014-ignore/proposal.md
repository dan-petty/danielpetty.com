# Proposal: #116

## Why
The job `Validate K8s / Validate` failed on each pull request from 2026-11-27 (#116). The entry for KSV-0014 in `.trivyignore.yaml` had `expired_at: 2026-11-27`, and trivy does not apply an entry after its date. Trivy then found KSV-0014 (HIGH, `readOnlyRootFilesystem`) in `pixelfed-web`, `pixelfed-horizon`, `pixelfed-scheduler` and `pixelfed-setup`. The entry also named #31 as its tracking issue, and #31 is closed.

## What Changes
- The KSV-0014 entry of `.trivyignore.yaml` expires on 2026-11-30.
- The `statement` of the entry names the open tracking issue #115, the date of the first entry and the last date that an agent can give.
- The change has no spec delta (`skip_specs: true`): it changes a scanner file of CI, and no workload or behavior that a consumer observes.

## Capabilities
- None.

## Impact
- The K8s check passes again, and the blocked pull requests can pass it.
- The manifests and the live pods do not change. #115 sets a read-only root on the four containers and removes the entry.

## Feasibility
- The fault, from run 45975600263 of pull request #114: trivy 0.76.2 found KSV-0014 in the four containers, in the renders of both kustomize roots.
- Reproduced on 2026-11-27 with `scripts/k8s-validate.sh` of the pinned infra commit (v0.21.1), trivy 0.76.2 and the same 88 rendered files. With the old file, `k8s-validate.sh trivy` exits 1 with 8 KSV-0014 findings. With the new file, it exits 0.
- A fix of the manifests is not small. The image `ghcr.io/jippi/docker-pixelfed` (Pixelfed 0.15.2, `apache-8.4-bookworm`) writes `/docker/templates/etc/` into `/etc` at startup (`/docker/entrypoint.d/05-templating.sh`), and `php artisan storage:link` in the setup Job writes below `/var/www/public`. Each container needs volumes for these paths and a live rollout test. #115 holds that work.
- The renewal follows "Judging a Trivy-config Alert" in the SECURITY.md of devops-cli: an agent renews an entry for 3 days, for at most 14 days in all. The first entry is from 2026-11-23, so 2026-11-30 is in the limit, and 2026-12-07 is the last date.
- The change fits one pull request.

## Existing Tool Considered
- The `expired_at` field of the trivy ignore file covers the need, and the K8s check reads that file. The change builds nothing and deletes no internal code.

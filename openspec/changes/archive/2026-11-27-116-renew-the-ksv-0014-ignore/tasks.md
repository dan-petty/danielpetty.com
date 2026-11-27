# Tasks

## 1. Scanner file

- [x] 1.1 Set `expired_at: 2026-11-30` on the KSV-0014 entry of `.trivyignore.yaml`, and name #115 in its `statement`
  - Verification: get `scripts/k8s-validate.sh` of dan-petty/infra at the commit that `.github/workflows/ci.yml` pins. Set `RENDERED` to an empty folder, `TRIVY_IGNORE_FILE=.trivyignore.yaml` and `KUSTOMIZE_ROOTS` to the two roots of `ci.yml`. Run `k8s-validate.sh render`, then `k8s-validate.sh trivy`: it exits 0. The check `Validate K8s / Validate` runs the same steps.

## Workflow follow-up

- #115 sets a read-only root on the four Pixelfed containers and removes the entry before 2026-12-07.

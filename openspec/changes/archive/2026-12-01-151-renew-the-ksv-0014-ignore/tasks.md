# Tasks

## 1. Scanner file

Kind: data.

- [x] 1.1 Set `expired_at: 2026-12-04` on the `KSV-0014` entry of `.trivyignore.yaml`
  - Verification: `$ k8s-validate.sh render` and `k8s-validate.sh trivy` of the pinned library exit 0

## Workflow follow-up

- #115 sets a read-only root on the four Pixelfed containers and removes the entry before 2026-12-07.

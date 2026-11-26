# Tasks

## 1. Manifests

- [x] 1.1 Set `INSTANCE_SOFTWARE_UPDATE_DISABLE_FAILED_WARNING=true` in `k8s/pixelfed/settings/.env`
  - Verification: `$ kustomize build k8s/pixelfed`

## 2. Documents

- [x] 2.1 Say in `README.md`, "Operational Considerations", that Renovate updates Pixelfed and that the admin page shows no update state
  - Verification: `$ grep -n "Renovate updates the image of Pixelfed" README.md`

## Workflow follow-up

- Pending a person: open the admin page after the rollout and look for the warning.

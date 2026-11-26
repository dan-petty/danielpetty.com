# Tasks

## 1. Manifests

- [x] 1.1 Set `Cache-Control: private, no-cache` in the Middleware `gallery-no-cache` of `k8s/pixelfed/gallery/ingress.yaml`
  - Verification: `$ kustomize build k8s/pixelfed`

## 2. Documents

- [x] 2.1 Name the value in the point "Cache" of `README.md` and in the section "Gallery on the Cluster" of `ARCHITECTURE.md`
  - Verification: `$ grep -n "private, no-cache" README.md ARCHITECTURE.md`

## Workflow follow-up

- Pending a person: reload `/gallery/` one time with no cache (Ctrl+Shift+R) in each browser that showed the page in the 8 hours before the rollout.

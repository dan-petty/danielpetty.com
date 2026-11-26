# Tasks

## 1. Manifests

- [x] 1.1 Add the Ingress `pixelfed-gallery` for `/gallery` and the Middleware `gallery-no-cache` to `k8s/pixelfed/gallery/ingress.yaml`
  - Verification: `$ kustomize build k8s/pixelfed`

## 2. Documents

- [x] 2.1 Add the route to the table and to the section "Gallery on the Cluster" of `ARCHITECTURE.md`, and to the point "Cache" of `README.md`
  - Verification: `$ grep -n "gallery-no-cache" ARCHITECTURE.md`

## Workflow follow-up

- Pending a person: reload `/gallery/` one time with no cache (Ctrl+Shift+R) in each browser that showed the page in the 8 hours before the rollout.

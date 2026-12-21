# Proposal

## Why

Issue #337: `RunningImageCriticalVulnerability` fires for two images that `k8s/pixelfed/` names:

- `ghcr.io/jippi/docker-pixelfed` `v0.15.2-docker0-apache-8.4-bookworm`, used by the Pixelfed Deployments, the CronJob `pixelfed-tiler` and the Job `pixelfed-setup`, has 3 CRITICAL findings with a fixed version.
- `ghcr.io/cloudnative-pg/postgresql:18.6` of the Cluster `pixelfed-db` in `k8s/pixelfed/cluster.yaml` has PyJWT 2.13.0 (fix 2.14.0) and certifi 2026.7.22 (fix 2026.10.18). Renovate cannot move the legacy `18.6` image tag. The `18.7-standard-trixie` image with digest `sha256:4c7059a6c3e560e40347075e8a929c6a62aa3ca87daa0b7d53129f90212de6d5` has 0 CRITICAL findings in a `trivy image` scan on 2026-12-21.

## What Changes

- Set `spec.imageName` of Cluster `pixelfed-db` in `k8s/pixelfed/cluster.yaml` to `ghcr.io/cloudnative-pg/postgresql:18.7-standard-trixie@sha256:4c7059a6c3e560e40347075e8a929c6a62aa3ca87daa0b7d53129f90212de6d5`.
- Confirm with a read-only query that database `pixelfed` uses collation `C` before moving the database image, and run no reindex.
- Read the 3 CRITICAL findings of `ghcr.io/jippi/docker-pixelfed` from the live `VulnerabilityReport` objects. Move the `images` pin in `k8s/pixelfed/kustomization.yaml` to a `ghcr.io/jippi/docker-pixelfed` release that holds the fix, so the Deployments, the CronJob `pixelfed-tiler` and the Job `pixelfed-setup` run it.
- When no release of `ghcr.io/jippi/docker-pixelfed` holds the fix, add one `vulnerabilities` entry for each CRITICAL finding to `.trivyignore.yaml` with an `expired_at` date no more than 14 days after the change date and a `statement` that records the reason. A risk accepted past the 14-day limit stays with a person.
- Add the capability `pixelfed-images` with requirements for the database image, the collation check, the Pixelfed image pin, the recorded risk and the post-sync report check.
- The change fits one pull request.

## Capabilities

### New Capabilities

- `pixelfed-images`: the container image pins of the Pixelfed workloads and its database, the collation check before a database image move, and the record of a CRITICAL finding that no image release fixes.

### Modified Capabilities

None.

## Impact

- Manifests: `k8s/pixelfed/cluster.yaml`, and `k8s/pixelfed/kustomization.yaml` when a release holds the fix.
- Risk record: `.trivyignore.yaml` when no release holds the fix.
- Live system: the single `pixelfed-db` instance restarts once on the new image; the Pixelfed Deployments, the CronJob `pixelfed-tiler` and the Job `pixelfed-setup` roll to the new Pixelfed image after the Argo CD sync.

## Feasibility

**Premise verdict:** holds

- `kubectl kustomize k8s/pixelfed` renders `ghcr.io/jippi/docker-pixelfed:v0.15.2-docker0-apache-8.4-bookworm@sha256:22b86f9b3f19d7c527d0335fd0325b04561397592949018aee74009ceb061322` on 6 container entries: the `init-config`, `pixelfed-web`, `pixelfed-horizon` and `pixelfed-scheduler` containers of the Deployments, the `pixelfed-tiler` CronJob and the `pixelfed-setup` Job. The pin is at `k8s/pixelfed/kustomization.yaml:46` with `newTag` at line 48, and the raw manifests name the image at `k8s/pixelfed/deployment.yaml`, `k8s/pixelfed/gallery/cronjob.yaml` and `k8s/pixelfed/job.yaml`.
- `kustomize build k8s/pixelfed` renders `spec.imageName: ghcr.io/cloudnative-pg/postgresql:18.6@sha256:899d3ed526b659d77935ddee0e6bf2d69dbbf17d3d8c6486ca8cfd04bd3c18533` at `k8s/pixelfed/cluster.yaml:12` for Cluster `pixelfed-db`, so the legacy `18.6` image is present in the manifests.
- Issue #337 records the live read-only query on database `pixelfed` on 2026-12-21 returning collation `C`, and `skopeo inspect` on 2026-12-21 confirms that tag `18.7-standard-trixie` of `ghcr.io/cloudnative-pg/postgresql` has digest `sha256:4c7059a6c3e560e40347075e8a929c6a62aa3ca87daa0b7d53129f90212de6d5`. The issue also records 0 CRITICAL findings for that digest in `trivy image` on 2026-12-21.
- This workspace has no kubeconfig: `kubectl get vulnerabilityreports -n danielpetty-com-pixelfed -o wide` fails to reach `localhost:8080`, so the live vulnerability reports and the live collation query were not read in this run. The tasks read them before making the changes and stop when the collation is not `C`.
- `.trivyignore.yaml` holds a `misconfigurations` judgment for KSV-0109 and accepts a `vulnerabilities` list with `id`, `paths`, `expired_at` and `statement` fields, as the trivy filtering documentation records. The change adds no code and deletes no internal code.

## Existing Tool Considered

Renovate (`https://deps.dev/npm/renovate`, AGPL-3.0-only, maintained) updates container image tags in Kubernetes YAML, and the alternatives check on #337 records the verdict `partly`: it can update the `ghcr.io/jippi/docker-pixelfed` pin, but it cannot move the legacy `ghcr.io/cloudnative-pg/postgresql` system image tag and it does not read vulnerability reports for fix versions. Trivy scans candidate images and reads the `VulnerabilityReport` objects; the `.trivyignore.yaml` file records a risk with an end date. The change builds no own tool, adds no internal code and deletes no internal code.

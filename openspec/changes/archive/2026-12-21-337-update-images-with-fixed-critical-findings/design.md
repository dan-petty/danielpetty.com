# Design

## Context

See `proposal.md` for the two alerts and the issue. `k8s/pixelfed/kustomization.yaml` holds the single pin for `ghcr.io/jippi/docker-pixelfed` in its `images` block, which rewrites the 6 container references of the Deployments, the CronJob `pixelfed-tiler` and the Job `pixelfed-setup`. `k8s/pixelfed/cluster.yaml:12` holds the `pixelfed-db` image as tag and digest. The repository also holds `.trivyignore.yaml`, whose schema accepts a `vulnerabilities` list with `expired_at` dates.

Sample source: `kubectl get vulnerabilityreports -n danielpetty-com-pixelfed -o json` (schema: https://raw.githubusercontent.com/aquasecurity/trivy-operator/main/deploy/helm/crds/aquasecurity.github.io_vulnerabilityreports.yaml). The schema defines `report.vulnerabilities[]` with `vulnerabilityID`, `resource`, `installedVersion`, `fixedVersion` and `severity`; `severity` includes `CRITICAL`.

## Goals / Non-Goals

**Goals:**

- Pin `pixelfed-db` to the `18.7-standard-trixie` image with digest `sha256:4c7059a6c3e560e40347075e8a929c6a62aa3ca87daa0b7d53129f90212de6d5`.
- Confirm collation `C` before the move and run no reindex.
- Move the Pixelfed image pin to a release with the fix, or record each unfixed CRITICAL finding with an expiry of at most 14 days.
- Prove both changes with the rendered manifests and the live cluster after the Argo CD sync.

**Non-Goals:**

- No PostgreSQL major upgrade, no new Cluster, no database restore.
- No reindex and no change to the database data.
- No edit of the homelab Trivy Operator configuration or of the homelab repository.
- No rewrite of the raw `image:` lines in `deployment.yaml`, `gallery/cronjob.yaml` and `job.yaml`, which the kustomization `images` block overrides.

## Decisions

- **Read the findings from the live reports and choose the Pixelfed release with `trivy image`**: Run `kubectl get vulnerabilityreports -n danielpetty-com-pixelfed -o json` and select `report.vulnerabilities[]` with `severity == "CRITICAL"` and a non-empty `fixedVersion` for the digest of `ghcr.io/jippi/docker-pixelfed`. List the releases with `skopeo list-tags docker://ghcr.io/jippi/docker-pixelfed`, and scan each candidate with `trivy image --severity CRITICAL --ignore-unfixed --quiet ghcr.io/jippi/docker-pixelfed:<tag>`. Choose the newest release whose scan reports no fixed CRITICAL finding and whose image keeps the Apache/PHP variant that the current volumes and entrypoint expect, and read its digest with `skopeo inspect docker://ghcr.io/jippi/docker-pixelfed:<tag>`. The report tells which vulnerability IDs and packages the deployed image holds; the scan proves the candidate release fixes them.
- **Move the Pixelfed pin only in `k8s/pixelfed/kustomization.yaml`**: The `images` entry at line 46 rewrites all 6 rendered container references, so one `newTag: <tag>@sha256:<digest>` update moves the 3 Deployments, the CronJob `pixelfed-tiler` and the Job `pixelfed-setup` together. Editing the 6 raw `image:` lines in the three manifests would create a second pin that Renovate and this change must keep in sync, and the raw lines already differ from the rendered digest (`sha256:da512d109...` raw, `sha256:22b86f9b...` rendered).
- **Record a risk in `.trivyignore.yaml` with the documented Trivy YAML fields**: When no release holds the fix, add each CRITICAL vulnerability ID under `vulnerabilities` with `id`, `statement` citing the issue and the reason, and `expired_at` no more than 14 days after the change date. The Trivy filtering documentation lists these fields and states that an entry is not valid after `expired_at`. `paths` is optional for vulnerabilities, so each entry covers the vulnerable package path in the image without naming a private path. A person decides any acceptance past 14 days.
- **Move `pixelfed-db` in place with tag and digest, and no reindex**: The live query on 2026-12-21 returned collation `C`, and the `C` collation depends on byte order rather than the operating system locale of the image, so the change from the bookworm system image to trixie needs no reindex. The task runs the query again before the sync and stops if the value is not `C`. Keeping tag and digest pins the exact image that `trivy image` scanned. A completed base backup less than 26 hours old is checked before the move, as the backup runbook requires; a single CloudNativePG instance restarts once.
- **Put the database collation check before the image change, not after**: A reindex after the fact would be unnecessary work and the issue asks for none; a query before the change makes the precondition visible in the pull request.

## Rejected alternatives

- **Wait for Renovate to move `ghcr.io/cloudnative-pg/postgresql:18.6`**: Renovate holds no update for the legacy `18.6` system image tag, as the issue records, so the alert would stay.
- **Run `REINDEX DATABASE pixelfed` after the move**: Issue #337 records collation `C` on 2026-12-21, and a `C` collation needs no reindex when the OS image changes; the reindex would add a write-heavy operation and downtime for no change.
- **Restore into a new Cluster with the 18.7 image**: A minor 18.x image change keeps the PostgreSQL 18 data directory and the operator restarts the single instance; a new Cluster adds a recovery and a data move that the issue does not ask for.
- **Pin the 18.7 image by tag without its digest**: The `trivy image` result of 2026-12-21 was measured on digest `sha256:4c7059a6c3e560e40347075e8a929c6a62aa3ca87daa0b7d53129f90212de6d5`; a mutable tag could point to another digest and lose the scan that the issue relies on.
- **Edit the raw `image:` lines of the three Pixelfed manifests instead of the kustomization pin**: The kustomize `images` entry replaces every one of the 6 references, and the raw lines are already stale, so the render would still use the old digest.
- **Add a `.trivyignore.yaml` entry unconditionally**: When a fixed release exists, the image move clears the finding and an ignore entry would only hide a regression.
- **Leave an unfixed finding with no expiry or with a date past 14 days**: `.trivyignore.yaml` accepts `expired_at`, and the repository rules leave a risk accepted past the 14-day limit to a person.

## Risks / Trade-offs

- A new Pixelfed release may change the image entrypoint or the paths that the read-only-root volumes mount → the task checks the web health endpoint and the setup Job after the sync, and the post-merge check catches a failing rollout within 7 days.
- The single `pixelfed-db` instance is unavailable for about a minute when the operator restarts it on the 18.7 image → Pixelfed retries database connections, and the post-merge check confirms the Cluster is healthy and the pod runs the new digest.
- The trixie image may change the set of packages in the container → `trivy image` scanning of the digest showed 0 CRITICAL findings on 2026-12-21, and the post-merge report check repeats the proof on the live cluster.
- `.trivyignore.yaml` is read by the `Validate K8s` config scan in this repository, not by the Trivy Operator in the homelab cluster → the file records the accepted risk with an end date as the issue asks; the live `RunningImageCriticalVulnerability` report is cleared by a release that holds the fix, or the post-merge check records the remaining finding and its risk date.

## Open Questions

- If no `ghcr.io/jippi/docker-pixelfed` release holds the fix and a CRITICAL finding remains after the 14-day risk entry expires, the next step is a follow-up issue for a homelab exception or a new upstream release; the acceptance criteria of this change only require the recorded risk with an end date.
- If the newest fixed release changes the PHP or Apache variant, the implementer chooses the newest fixed release that starts with the current volumes and passes the health check; a variant that changes the required mounted paths needs a separate change.

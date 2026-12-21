# pixelfed-images Specification

## Purpose

Container image pins of the Pixelfed workloads and its database, the collation check before a database image move, and the record of a CRITICAL finding that no image release fixes.

## Requirements

### Requirement: Database image uses the 18.7 trixie digest
The Cluster `pixelfed-db` SHALL set `spec.imageName` to `ghcr.io/cloudnative-pg/postgresql:18.7-standard-trixie@sha256:4c7059a6c3e560e40347075e8a929c6a62aa3ca87daa0b7d53129f90212de6d5`.

#### Scenario: The render names the 18.7 digest
- **WHEN** an agent runs `kubectl kustomize k8s/pixelfed`
- **THEN** the output sets `spec.imageName` of the Cluster `pixelfed-db` to `ghcr.io/cloudnative-pg/postgresql:18.7-standard-trixie@sha256:4c7059a6c3e560e40347075e8a929c6a62aa3ca87daa0b7d53129f90212de6d5`

#### Scenario: The live pod runs the 18.7 image
- **WHEN** an agent runs `kubectl -n danielpetty-com-pixelfed get cluster pixelfed-db -o jsonpath='{.spec.imageName}'`, `kubectl -n danielpetty-com-pixelfed get pods -l cnpg.io/cluster=pixelfed-db -o jsonpath='{.items[*].spec.containers[*].image}'` and `kubectl -n danielpetty-com-pixelfed get pods -l cnpg.io/cluster=pixelfed-db` after the Argo CD sync
- **THEN** the first command prints the 18.7 digest, the second command output holds the same image, and the pod is `Running`

### Requirement: Collation C needs no reindex before the 18.7 move
The change SHALL confirm with a read-only query that database `pixelfed` uses collation `C` before moving `pixelfed-db` to the 18.7 image, and SHALL run no reindex.

#### Scenario: The collation query returns C before the move
- **WHEN** an agent runs `kubectl exec -n danielpetty-com-pixelfed pixelfed-db-1 -- psql -U pixelfed -d pixelfed -Atc "SELECT datcollate FROM pg_database WHERE datname='pixelfed'"` before the Argo CD sync of the 18.7 image
- **THEN** the command prints `C` and the agent moves the image with no reindex command

#### Scenario: The collation is not C before the move
- **WHEN** the collation query prints a value other than `C`
- **THEN** the agent changes no database image, posts the query output on the issue and stops

### Requirement: Pixelfed image pin names a release with the fix
When a `ghcr.io/jippi/docker-pixelfed` release holds the fix, the `images` entry of `k8s/pixelfed/kustomization.yaml` SHALL set `newTag` to that release's tag and digest, so the Deployments, the CronJob `pixelfed-tiler` and the Job `pixelfed-setup` run that image.

#### Scenario: The render moves every Pixelfed workload to the fixed release
- **WHEN** an agent runs `kubectl kustomize k8s/pixelfed` after updating the pin to the selected release
- **THEN** every `ghcr.io/jippi/docker-pixelfed` image line of the output names the selected release tag and digest, including the containers of the Deployments, the CronJob `pixelfed-tiler` and the Job `pixelfed-setup`

#### Scenario: The report holds no fixed CRITICAL finding for the new image
- **WHEN** a release holds the fix, the agent moves the pin, and the agent runs `kubectl get vulnerabilityreports -n danielpetty-com-pixelfed -o wide` after the Argo CD sync
- **THEN** no report for the new `ghcr.io/jippi/docker-pixelfed` image lists a CRITICAL finding with a `fixedVersion`

### Requirement: An unfixed Pixelfed finding is a recorded risk
When no `ghcr.io/jippi/docker-pixelfed` release holds the fix, `.trivyignore.yaml` SHALL hold under `vulnerabilities` one entry for each CRITICAL finding of the image, with its `id`, a `statement` and an `expired_at` date no more than 14 days after the change date.

#### Scenario: The risk entries are valid and expire within 14 days
- **WHEN** an agent runs `pre-commit run --files .trivyignore.yaml` and `git grep -n -E 'vulnerabilities:|id:|expired_at:|statement:' .trivyignore.yaml` on a checkout after the change
- **THEN** pre-commit exits `0`, and each CRITICAL finding of `ghcr.io/jippi/docker-pixelfed` has an entry whose `expired_at` date is no more than 14 days after the change date

### Requirement: The namespace shows no unfixed CRITICAL finding after the release
After the Argo CD sync of the release, within 7 days, the namespace `danielpetty-com-pixelfed` SHALL show no `RunningImageCriticalVulnerability` for `ghcr.io/jippi/docker-pixelfed` or `ghcr.io/cloudnative-pg/postgresql`, or each finding left SHALL have a recorded risk with an end date.

#### Scenario: Read the vulnerability reports after the release
- **WHEN** an agent runs `kubectl get vulnerabilityreports -n danielpetty-com-pixelfed -o wide` after the Argo CD sync of the release and no later than 7 days after it
- **THEN** no report lists a CRITICAL finding with a `fixedVersion` for either image, or each finding left has an entry with an `expired_at` date in `.trivyignore.yaml`

# Proposal

## Why

Trivy reports KSV-0014 (HIGH) for the `pixelfed-web`, `pixelfed-horizon`, `pixelfed-scheduler` and `pixelfed-setup` containers because none of them sets `securityContext.readOnlyRootFilesystem` (#115). A temporary `.trivyignore.yaml` entry hides the finding, and its date at `.trivyignore.yaml:15:` `expired_at: 2026-11-30` has passed. The change gives each container a read-only root and a volume for each path it writes, and removes the entry.

## What Changes

- Set `securityContext.readOnlyRootFilesystem: true` on the `pixelfed-web`, `pixelfed-horizon` and `pixelfed-scheduler` containers in `k8s/pixelfed/deployment.yaml`, and mount an `emptyDir` named `tmp` at `/tmp` in each of them.
- Mount `emptyDir` volumes at `/etc/apache2`, `/etc/php`, `/run`, `/shared/proxy/conf.d` and `/var/log/apache2` in the `pixelfed-web` container, and add the `init-config` init container that copies the image's `/etc/apache2` and `/etc/php` into their volumes and creates `/run/apache2` and `/run/lock/apache2`.
- Mount the `app/public` folder of the `storage` volume at `/var/www/public/storage` in the `pixelfed-web` container with `subPath`, so the `php artisan storage:link` of the image's startup writes no link.
- Set `readOnlyRootFilesystem: true` on the `pixelfed-setup` container in `k8s/pixelfed/job.yaml`, and mount an `emptyDir` at `/var/www/public` and at `/tmp`.
- Remove the four `ignore-check.kube-linter.io/no-read-only-root-fs` annotations from `k8s/pixelfed/deployment.yaml` and `k8s/pixelfed/job.yaml`.
- Remove the `KSV-0014` entry from `.trivyignore.yaml` and leave `misconfigurations: []`.
- Record the read-only root, the volumes and the `init-config` init container in the Pixelfed sections of `ARCHITECTURE.md`, and rewrite the exception SC1.
- Add five requirements to the capability `pixelfed-settings` that name the config scan, the live `kubectl` checks and the `Validate K8s / Validate` job as their proof.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pixelfed-settings`: The four Pixelfed containers run with a read-only root filesystem, The web container keeps its configuration in mounted volumes, The workers and the setup Job write only to mounted volumes, The trivy ignore file holds no KSV-0014 entry, An upload on the live host gets its thumbnail from Horizon

## Impact

- Code: `k8s/pixelfed/deployment.yaml`, `k8s/pixelfed/job.yaml`, `.trivyignore.yaml`
- Documents: `ARCHITECTURE.md`

## Feasibility

- The finding of `problem` is answered: the scenario `The scan finds no KSV-0014 in the Pixelfed objects` names in its `then` two live checks, `kubectl -n danielpetty-com-pixelfed get deploy pixelfed-web pixelfed-horizon pixelfed-scheduler -o jsonpath='{.items[*].spec.template.spec.containers[*].securityContext.readOnlyRootFilesystem}'` and the same `get job` for `pixelfed-setup`, so each changed manifest `k8s/pixelfed/deployment.yaml` and `k8s/pixelfed/job.yaml` has a live check as its proof and no test that reads the file.
- The premise is confirmed by the probe lines "The path `.trivyignore.yaml` is a file of the staging commit." and "The path `securityContext.readOnlyRootFilesystem` is no file of the staging commit. No commit in the history deleted or renamed it.": the ignore file exists, and the field of the issue is a YAML field and no path.
- The call `read_file .trivyignore.yaml` shows `.trivyignore.yaml:5:` `- id: KSV-0014`, its four object paths at lines 7 to 10, and `.trivyignore.yaml:15:` `expired_at: 2026-11-30`, so the entry hides the finding of the four named objects and its date has passed.
- The call `references no-read-only-root-fs` answers "files 2, lines 4": `k8s/pixelfed/deployment.yaml:11:` `ignore-check.kube-linter.io/no-read-only-root-fs: "Pixelfed upstream entrypoint renders templates into /etc and writes runtime configs"`, the same line at lines 193 and 366, and `k8s/pixelfed/job.yaml:13:` `ignore-check.kube-linter.io/no-read-only-root-fs: "Pixelfed upstream entrypoint writes runtime configs"`; groups 1 and 3 change both files.
- The call `search_code readOnlyRootFilesystem` answers 6 hits under `k8s/` and none in the four containers: `k8s/pixelfed/deployment.yaml:53:` `readOnlyRootFilesystem: true`, `k8s/pixelfed/deployment.yaml:236:` `readOnlyRootFilesystem: true`, `k8s/pixelfed/deployment.yaml:408:` `readOnlyRootFilesystem: true` and `k8s/pixelfed/job.yaml:51:` `readOnlyRootFilesystem: true` sit in the `init-env` init containers, and the tiler has one at `k8s/pixelfed/gallery/cronjob.yaml:67:` `readOnlyRootFilesystem: true`.
- The call `read_file k8s/pixelfed/gallery/web-patch.yaml` shows `k8s/pixelfed/gallery/web-patch.yaml:14:` `mountPath: /var/www/public/gallery` with `readOnly: true` below it, so the image's public directory stays in place and only the `subPath` mount at `/var/www/public/storage` joins the gallery mount below it.
- A `find / -xdev -newermt` in the live `pixelfed-web` pod lists writes at start below `/shared/proxy/conf.d`, `/var/log/apache2` and `/var/www/public/storage` as well as `/etc/apache2`, `/etc/php`, `/run` and `/tmp`, and a local read-only run of the Pixelfed 0.15.2 image stops at `05-templating.sh` with `/shared/proxy/conf.d is not writable` until those three paths are volumes (design.md).
- The call `read_file k8s/pixelfed/gallery/cronjob.yaml` shows `k8s/pixelfed/gallery/cronjob.yaml:67:` `readOnlyRootFilesystem: true` beside its `emptyDir` at `k8s/pixelfed/gallery/cronjob.yaml:96:` `- name: tmp`, the pattern that group 1 copies for the three Deployments.
- The call `read_file k8s/pixelfed/kustomization.yaml` shows `k8s/pixelfed/kustomization.yaml:14:` `- deployment.yaml` and `k8s/pixelfed/kustomization.yaml:15:` `- job.yaml`, so one render holds every object of the change; the call `read_file k8s/pixelfed/valkey/kustomization.yaml` shows `k8s/pixelfed/valkey/kustomization.yaml:7:` `- https://github.com/dan-petty/infra//k8s/bases/valkey?ref=v0.24.3`, a remote base.
- The call `read_file .github/workflows/ci.yml` shows `.github/workflows/ci.yml:14:` `name: Validate K8s`, the root `.github/workflows/ci.yml:21:` `k8s/pixelfed` and `.github/workflows/ci.yml:24:` `trivy-ignorefile: .trivyignore.yaml`, so the job scans the render of the two changed files with that ignore file.
- The call `read_file ARCHITECTURE.md` shows `ARCHITECTURE.md:277:` `- **SC1 (Pixelfed Root Entrypoint and Writable Filesystem)**:` with the templates in `/etc` at line 278, so group 5 rewrites that exception.
- The call `search_code KSV-0014` answers 6 lines in 3 files and `references KSV-0014` answers "files 3, lines 6": `.trivyignore.yaml:5:` `- id: KSV-0014`, which group 4 changes, and the two documents of `openspec/changes/archive/2026-11-27-116-renew-the-ksv-0014-ignore/`, which stay as history and are recorded in `references` as unchanged.
- The call `read_spec pixelfed-settings` shows the capability with the requirements `No warning of a failed update check` and `OAuth client ids start at 100000`, so the five requirements of the delta are new names in `added`.
- The writes of the image are the reading of `ghcr.io/jippi/docker-pixelfed` in the issue, and this run did not check them: `docker` is `NOT_IN_RUNNER` and the step pod has no container engine, so the full set of written paths is `not checked`, and the live checks of groups 1 and 2 prove each mounted path.
- The calls `list_files` of the root and of the `k8s/pixelfed` tree show no `pyproject.toml`, no `src/` and no `tests/`, so no `uv run devops` command resolves in a clone; the manifest groups prove their work with a `process` and groups 3 and 4 with `! git grep`.
- First checks against the real system: `trivy config --severity HIGH k8s/pixelfed/deployment.yaml` and `trivy config --severity HIGH k8s/pixelfed/job.yaml` on a checkout must report no KSV-0014, then `kubectl kustomize` on the folder that holds `k8s/pixelfed/kustomization.yaml` with `trivy config --severity HIGH render.yaml` must report none for the whole render.
- Live checks: `kubectl -n danielpetty-com-pixelfed get pods -l app.kubernetes.io/part-of=pixelfed`, `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-horizon -- gosu www-data php artisan horizon:status`, `kubectl -n danielpetty-com-pixelfed get job pixelfed-setup -o jsonpath={.status.succeeded}` and `curl -s -o /dev/null -w '%{http_code}' https://pixelfed-danielpetty-com.example.com/api/service/health-check`.
- Preconditions of those commands: `kubectl kustomize` needs a checkout of the repository and a network, because `k8s/pixelfed/valkey/kustomization.yaml:7:` `- https://github.com/dan-petty/infra//k8s/bases/valkey?ref=v0.24.3` fetches a remote base; `trivy config` and `git grep` need a checkout of the repository; the live `kubectl` commands need a client of the cluster and a network; `curl` needs a network.
- Runner capabilities and failure classes: `trivy`, `kubectl`, `git` and `curl` are in the image, `kustomize` is `NOT_IN_RUNNER` so a person renders with the `kubectl kustomize` subcommand, and no group runs against the cluster from the step pod; a scan finding or a failed live check is failure class `test` with action `repair`, a container that writes a path outside its volumes is class `read_only_path` with action `wait`, and a render that cannot reach GitHub is failure class `provider` with action `retry`.
- The rule of the 14-day bound comes from `SECURITY.md` of devops-cli, and the probe says "The path `SECURITY.md` is no file of the staging commit. No commit in the history deleted or renamed it.", so the plan relies on the date in `.trivyignore.yaml:15:` `expired_at: 2026-11-30` and on no text of this repository.
- The context lists no overlap, no metric sender and no issue dependency, so `dependencies` is empty; this run called no GitHub tool and the open items are `not checked`.

## Existing Tool Considered

Kubernetes' `securityContext.readOnlyRootFilesystem` field and `emptyDir` volumes cover the need, and the `trivy config` scan of the `Validate K8s / Validate` job proves the result. The change builds no code, adds no program and deletes no internal code.

## Dependencies

None.

# Design

## Decisions

- **Fill the configuration volumes of the web container with the `init-config` init container, which copies the image's `/etc/apache2` and `/etc/php`**: An `emptyDir` at those paths hides the files that the image ships, and the templating script rewrites only some of them, so the copy keeps the base Apache and PHP files that the startup reads.
- **Mount an `emptyDir` at `/run` in the web container and have `init-config` create `/run/apache2` and `/run/lock/apache2`**: Debian's Apache writes its pid file below `/var/run/apache2` and its mutex below `/var/lock/apache2`, which are symlinks into `/run`, so a read-only root without those directories stops the start, and the live web check proves the start.
- **Set `readOnlyRootFilesystem: true` on the `init-config` init container, with `allowPrivilegeEscalation: false`, capabilities drop ALL plus `CHOWN`, `DAC_OVERRIDE` and `FOWNER`, and the resources of `init-env`**: KSV-0014 is reported for each container of a workload that lacks the field, so a new init container without it fails the job at `.github/workflows/ci.yml:14:` `name: Validate K8s`.
- **Mount an `emptyDir` at `/var/www/public` in the setup Job**: `php artisan storage:link` writes the link below `/var/www/public` at `k8s/pixelfed/job.yaml:99:` `gosu www-data php artisan storage:link`, the Job serves no traffic, and the link lives only in the Job's own filesystem today as well.
- **Mount no volume at `/var/www/public` in the web container**: The issue records that the web container writes only below `/etc` and `/tmp`, and the gallery ConfigMap mounts below the web root at `k8s/pixelfed/gallery/web-patch.yaml:14:` `mountPath: /var/www/public/gallery`, so the image's public directory stays in place.
- **Mount an `emptyDir` at `/tmp` in each of the four containers**: PHP writes upload and temporary files to `/tmp`, and the tiler already uses an `emptyDir` for the same need at `k8s/pixelfed/gallery/cronjob.yaml:96:` `- name: tmp`.
- **Remove the `KSV-0014` entry in the same change that sets the read-only root on all four containers**: The entry is past its date at `.trivyignore.yaml:15:` `expired_at: 2026-11-30`, the change carries the root fix, and a kept entry would only hide a regression.
- **Remove the `no-read-only-root-fs` kube-linter annotations from the three Deployments and the Job**: The annotation states that the entrypoint writes runtime configs at `k8s/pixelfed/deployment.yaml:11:` `ignore-check.kube-linter.io/no-read-only-root-fs: "Pixelfed upstream entrypoint renders templates into /etc and writes runtime configs"`, which no longer describes the containers once the writes land in volumes.
- **Keep the `run-as-non-root` exemption and the added capabilities of the four containers**: The image startup still runs as root to configure permissions and start Apache, and the issue asks only for a read-only root.
- **Give the scan scenario of the delta two live `kubectl` checks as its proof, beside the `trivy config` command**: The `Validate K8s / Validate` job is a name and not a command, and a test that reads `k8s/pixelfed/deployment.yaml` asserts a value of the file; a live `kubectl` read of the running workloads proves the field on the system that serves traffic.
- **Scan each manifest alone in its own group, and scan the whole render only after both manifests are fixed**: `k8s/pixelfed/kustomization.yaml:15:` `- job.yaml` puts the Job in the same render as the Deployments, so a whole-render scan in group 1 would report the Job's finding, which group 2 changes later.
- **Prove the manifest groups with the scans and the live checks in a `process`, and the two removals with `! git grep`**: The repository holds no `pyproject.toml` and no `src/`, so no `uv run devops` command resolves here, and the step pod has no client of the cluster and no network.

## Rejected alternatives

- **Mount an `emptyDir` at `/etc`**: It hides `/etc/passwd`, which `gosu` reads at `k8s/pixelfed/job.yaml:99:` `gosu www-data php artisan storage:link`.
- **Mount an `emptyDir` only at `/tmp` and leave `/etc` read-only in the web container**: The templating script writes into `/etc`, as `.trivyignore.yaml:12:` `Pixelfed upstream Apache and PHP entrypoints render templates into /etc and write runtime files.` states, so the web container fails on a read-only root without the `/etc` volumes.
- **Mount an `emptyDir` at `/var/www/public` in the web container and copy the image's directory into it**: The gallery ConfigMap mounts below that directory at `k8s/pixelfed/gallery/web-patch.yaml:14:` `mountPath: /var/www/public/gallery`, and the issue records no write of the web container there.
- **Use a PVC at `/var/www/public` for the setup Job**: The Job writes the link once per sync and serves no traffic, as its marker check at `k8s/pixelfed/job.yaml:98:` `if [ ! -f /var/www/storage/docker/once/storage:link ]; then` shows, so a PVC adds storage that the write does not need.
- **Remove `php artisan storage:link` from the Job**: The issue keeps the Job command, and `k8s/pixelfed/job.yaml:99:` `gosu www-data php artisan storage:link` is the line that the volume makes writable.
- **Use a `hostPath` volume for `/tmp`**: A `hostPath` ties the pod to a node, and the tiler uses an `emptyDir` for the same need at `k8s/pixelfed/gallery/cronjob.yaml:96:` `- name: tmp`.
- **Keep the `.trivyignore.yaml` entry until it expires**: The entry is past its date at `.trivyignore.yaml:15:` `expired_at: 2026-11-30`, and the root fix lands in this change, so the ignore would only hide a regression.
- **Leave the `init-config` init container without `readOnlyRootFilesystem`**: KSV-0014 is reported for each container that lacks the field, so the new init container fails the job at `.github/workflows/ci.yml:14:` `name: Validate K8s`.
- **Scan the whole render for KSV-0014 in group 1**: `k8s/pixelfed/kustomization.yaml:15:` `- job.yaml` puts the Job in the same render, and the Job gets its read-only root in group 2, so the scan of group 1 would report its finding and the step would stop.
- **Give the scan scenario only the `trivy config` command and the `Validate K8s / Validate` job name as its proof**: The validation refused that scenario, because a job name is no command and a test that reads `k8s/pixelfed/deployment.yaml` is no proof of a running container.

## Unchanged references

- `openspec/changes/archive/2026-11-27-116-renew-the-ksv-0014-ignore/proposal.md` (document): The archive records the earlier renewal of the entry, which already merged, and it stays as history.
- `openspec/changes/archive/2026-11-27-116-renew-the-ksv-0014-ignore/tasks.md` (document): The archived task list records the renewal that already merged and needs no change.

## Security

The change narrows what four root-running Pixelfed containers may write, from the whole container filesystem to the mounted volumes, and the `init-config` init container copies the image's `/etc/apache2` and `/etc/php` into `emptyDir` volumes and hands the Apache lock directory to `www-data`. A person must confirm on the live host that the web container writes only below `/etc/apache2`, `/etc/php`, `/run`, `/tmp`, `/var/www/storage` and `/var/www/bootstrap/cache`, that the setup Job writes only below `/var/www/public`, `/var/www/storage`, `/var/www/bootstrap/cache` and `/tmp`, that each pod is Ready after a delete, and that one upload gets its thumbnail. The `trivy config` scan, the `Validate K8s / Validate` job and the live `kubectl` checks fail if a container loses the read-only root or writes outside a volume.

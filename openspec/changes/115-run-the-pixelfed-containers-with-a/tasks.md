# Tasks

## 1. Run the three Pixelfed Deployments with a read-only root

Kind: other. Reads: `k8s/pixelfed/deployment.yaml`, `k8s/pixelfed/kustomization.yaml`, `k8s/pixelfed/gallery/web-patch.yaml`, `k8s/pixelfed/gallery/cronjob.yaml`. Changes: `k8s/pixelfed/deployment.yaml`.

- [x] 1.1 In `k8s/pixelfed/deployment.yaml`, set `readOnlyRootFilesystem: true` in the `securityContext` of the `pixelfed-web`, `pixelfed-horizon` and `pixelfed-scheduler` containers, and mount an `emptyDir` named `tmp` at `/tmp` in each of the three. Add the init container `init-config` to the web Deployment, on the Pixelfed image, with the command `sh -c 'cp -a /etc/apache2/. /config-dir/apache2/ && cp -a /etc/php/. /config-dir/php/ && mkdir -p /run-dir/apache2 /run-dir/lock/apache2 && chown www-data:www-data /run-dir/lock/apache2'`, the mounts `/config-dir/apache2`, `/config-dir/php` and `/run-dir`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, capabilities drop ALL with `CHOWN`, `DAC_OVERRIDE` and `FOWNER` added, and the resources of `init-env`. Mount the volumes `etc-apache2`, `etc-php`, `run` and `tmp` at `/etc/apache2`, `/etc/php`, `/run` and `/tmp` in the web container, and declare each of them as an `emptyDir`. Keep `/var/www/storage` and `/var/www/bootstrap/cache` as volumes, and leave the image's `/var/www/public` in place, and run this check by hand: Step 1: run `trivy config --severity HIGH k8s/pixelfed/deployment.yaml` on a checkout and confirm no KSV-0014 finding for the three Deployments; do not scan the whole render here, because the root of `k8s/pixelfed/kustomization.yaml` also holds the Job, which group 2 changes. Step 2: apply the change to the cluster, delete the three pods, and confirm each replacement pod is Running with every container ready. Step 3: run `kubectl -n danielpetty-com-pixelfed logs deploy/pixelfed-web -c pixelfed-web --tail=100` and confirm no read-only file system line, and confirm `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- test -s /etc/apache2/apache2.conf` exits 0.

## 2. Run the Pixelfed setup Job with a read-only root

Kind: other. Reads: `k8s/pixelfed/job.yaml`, `k8s/pixelfed/kustomization.yaml`, `k8s/pixelfed/valkey/kustomization.yaml`. Changes: `k8s/pixelfed/job.yaml`.

- [x] 2.1 In `k8s/pixelfed/job.yaml`, set `readOnlyRootFilesystem: true` in the `securityContext` of the `pixelfed-setup` container, and mount an `emptyDir` named `www-public` at `/var/www/public` and an `emptyDir` named `tmp` at `/tmp`, so `php artisan storage:link` writes the link into a volume, and run this check by hand: Step 1: run `trivy config --severity HIGH k8s/pixelfed/job.yaml` on a checkout and confirm no KSV-0014 finding. Step 2: on a workstation with a network, run `kubectl kustomize` on the folder that holds `k8s/pixelfed/kustomization.yaml`, write the output to `render.yaml` in a scratch folder, change to that folder and run `trivy config --severity HIGH render.yaml`, and confirm no KSV-0014 finding for any of the four objects; the render fetches the valkey base from GitHub, which needs the network. Step 3: delete the Job `pixelfed-setup`, let Argo CD create it again, and confirm `kubectl -n danielpetty-com-pixelfed get job pixelfed-setup -o jsonpath={.status.succeeded}` prints 1 with no read-only file system line in the log.

## 3. Remove the stale read-only-root ignore annotations

Kind: other. Reads: `k8s/pixelfed/deployment.yaml`, `k8s/pixelfed/job.yaml`. Changes: `k8s/pixelfed/deployment.yaml`, `k8s/pixelfed/job.yaml`.

- [x] 3.1 Delete the four `ignore-check.kube-linter.io/no-read-only-root-fs` annotations from `k8s/pixelfed/deployment.yaml` and `k8s/pixelfed/job.yaml`, because every container of the two workloads now sets `readOnlyRootFilesystem: true`
  - Verification: `$ ! git grep -n no-read-only-root-fs k8s/pixelfed/deployment.yaml k8s/pixelfed/job.yaml` passes

## 4. Remove the KSV-0014 ignore entry

Kind: other. Reads: `.trivyignore.yaml`, `k8s/pixelfed/deployment.yaml`, `k8s/pixelfed/job.yaml`. Changes: `.trivyignore.yaml`.

- [x] 4.1 Delete the `KSV-0014` entry from `.trivyignore.yaml`, with its four object paths and its statement, and leave the key `misconfigurations: []`, so the pinned trivy still finds its ignore file and the scan reports the finding no more
  - Verification: `$ ! git grep -n KSV-0014 .trivyignore.yaml` passes

## 5. Record the read-only root in the architecture document

Kind: other. Reads: `ARCHITECTURE.md`, `k8s/pixelfed/deployment.yaml`, `k8s/pixelfed/job.yaml`. Changes: `ARCHITECTURE.md`.

- [ ] 5.1 In the Pixelfed sections of `ARCHITECTURE.md`, state that the four containers run with a read-only root, list the volumes: `/etc/apache2`, `/etc/php`, `/run` and `/tmp` for the web container, `/tmp` for the horizon worker and the scheduler, and `/var/www/public` and `/tmp` for the setup Job, and name the `init-config` init container that fills the configuration volumes. Rewrite the exception SC1 so it records that the root filesystem is read-only and that every write lands in a volume, and run this check by hand: Read the Pixelfed sections of `ARCHITECTURE.md` and confirm that each of the four containers, the `init-config` init container, each of its volumes and the rewritten SC1 are described.
- [ ] 5.2 Edit `ARCHITECTURE.md` to describe the read-only root, the volumes and the `init-config` init container of the four Pixelfed containers: name the field `readOnlyRootFilesystem: true` and the `init-config` init container, and remove the words `Writable Filesystem` from the title of SC1
  - Verification: `$ grep -n -F 'readOnlyRootFilesystem: true' ARCHITECTURE.md`, `$ grep -n -F init-config ARCHITECTURE.md` and `$ ! git grep -n -F 'Writable Filesystem' ARCHITECTURE.md` pass

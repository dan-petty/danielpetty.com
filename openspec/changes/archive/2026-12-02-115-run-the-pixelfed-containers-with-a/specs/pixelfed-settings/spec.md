## ADDED Requirements

### Requirement: The four Pixelfed containers run with a read-only root filesystem
The `pixelfed-web`, `pixelfed-horizon`, `pixelfed-scheduler` and `pixelfed-setup` containers SHALL set `securityContext.readOnlyRootFilesystem` to `true`, and each path that one of them writes SHALL be a mounted volume. The `init-config` init container of the web Deployment SHALL set `readOnlyRootFilesystem` to `true` as well.

#### Scenario: The scan finds no KSV-0014 in the Pixelfed objects
- **WHEN** `trivy config --severity HIGH` scans `k8s/pixelfed/deployment.yaml` and `k8s/pixelfed/job.yaml` on a checkout, and the render of `k8s/pixelfed/kustomization.yaml` is applied to the live cluster
- **THEN** the scan reports no `KSV-0014` finding, `kubectl -n danielpetty-com-pixelfed get deploy pixelfed-web pixelfed-horizon pixelfed-scheduler -o jsonpath='{.items[*].spec.template.spec.containers[*].securityContext.readOnlyRootFilesystem}'` prints `true` for every container, and `kubectl -n danielpetty-com-pixelfed get job pixelfed-setup -o jsonpath='{.spec.template.spec.containers[*].securityContext.readOnlyRootFilesystem}'` prints `true`

#### Scenario: Each pod comes back Ready after a delete
- **WHEN** a person applies the render of `k8s/pixelfed/deployment.yaml` and deletes each Pixelfed pod with `kubectl -n danielpetty-com-pixelfed delete pod -l app.kubernetes.io/part-of=pixelfed`
- **THEN** `kubectl -n danielpetty-com-pixelfed get pods -l app.kubernetes.io/part-of=pixelfed` lists each replacement pod as `Running` with every container ready

### Requirement: The web container keeps its configuration in mounted volumes
The `pixelfed-web` container SHALL mount `emptyDir` volumes at `/etc/apache2`, `/etc/php`, `/run`, `/tmp`, `/shared/proxy/conf.d` and `/var/log/apache2`, and the storage folder `app/public` at `/var/www/public/storage` with `subPath`. The `init-config` init container SHALL fill `/etc/apache2`, `/etc/php` and `/run` before the web container starts. The web container MUST answer `GET /api/service/health-check` with HTTP 200 after a restart.

#### Scenario: The templating script writes into the mounted configuration volumes
- **WHEN** a person deletes the `pixelfed-web` pod of `k8s/pixelfed/deployment.yaml` and runs `kubectl -n danielpetty-com-pixelfed logs deploy/pixelfed-web -c pixelfed-web --tail=100`
- **THEN** the log holds `Configuration complete; ready for start up` and no read-only file system error or `is not writable` line, and `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-web -- test -s /etc/apache2/apache2.conf` exits `0`

### Requirement: The workers and the setup Job write only to mounted volumes
The `pixelfed-horizon` and `pixelfed-scheduler` containers SHALL mount an `emptyDir` at `/tmp` and SHALL keep `/var/www/storage` and `/var/www/bootstrap/cache` as volumes, and the `pixelfed-setup` container SHALL mount an `emptyDir` at `/var/www/public` and at `/tmp`. The workers MUST process the queue after a restart, and the setup Job MUST reach one success.

#### Scenario: The workers and the Job run after a restart
- **WHEN** a person deletes the worker pods of `k8s/pixelfed/deployment.yaml` and the Job of `k8s/pixelfed/job.yaml` and runs `kubectl -n danielpetty-com-pixelfed exec deploy/pixelfed-horizon -- gosu www-data php artisan horizon:status`
- **THEN** the command prints `Horizon is running.`, and `kubectl -n danielpetty-com-pixelfed get job pixelfed-setup -o jsonpath={.status.succeeded}` prints `1`

### Requirement: The trivy ignore file holds no KSV-0014 entry
The file `.trivyignore.yaml` MUST NOT hold a `KSV-0014` entry, and the config scan MUST report no `KSV-0014` finding for the four Pixelfed containers.

#### Scenario: The ignore file holds no KSV-0014 entry
- **WHEN** `git grep -n KSV-0014 .trivyignore.yaml` runs on a checkout after the change, and the `Validate K8s / Validate` job runs `trivy config` on the render with that file
- **THEN** the search prints no line and exits `1`, and the scan of the render reports no `KSV-0014` finding

### Requirement: An upload on the live host gets its thumbnail from Horizon
A person MUST upload a photo on the live host after the merge, and the photo MUST get its thumbnail from the Horizon worker of the `pixelfed-horizon` Deployment.

#### Scenario: The upload gets a thumbnail
- **WHEN** a person uploads a photo on the live host of `k8s/pixelfed/deployment.yaml` and runs `kubectl -n danielpetty-com-pixelfed logs deploy/pixelfed-horizon --tail=100`
- **THEN** the photo page shows the thumbnail, and the log holds the finished media job with no error

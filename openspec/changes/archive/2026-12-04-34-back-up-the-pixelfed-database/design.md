# Design

## Decisions

- **Database: the Barman Cloud plugin of CloudNativePG** (`ObjectStore`, `plugins` entry, `ScheduledBackup` with `method: plugin`, `retentionPolicy`). It gives continuous WAL archiving and base backups, so a restore can stop at a target time before a bad migration. The operator already runs the plugin, and CloudNativePG 1.32.0 removes the in-tree `barmanObjectStore`, so a new Cluster must not use it. Source: CloudNativePG plugin-barman-cloud documentation (usage, retention) and the CloudNativePG release-1.30 appendix on `barmanObjectStore`.
- **Media: K8up** (`k8up.io/backup` on the claim, `Schedule`, `PodConfig`). K8up is installed with `skipWithoutAnnotation: true`, and the Mattermost, Gitea and llm namespaces use the same shape. The PodConfig runs the job as user 33, the `www-data` of the Pixelfed image, so it reads each file. Source: K8up documentation (Schedule, PodConfig).
- **Restic password: Password generator, PushSecret and ExternalSecret**, the pattern of the other generated values of this repository. No agent sees the value. The remote key starts with `danielpetty-com-pixelfed.`, as the store requires.
- **Retention**: the plugin keeps 30 days with base backups each day. K8up keeps 7 daily and 4 weekly snapshots, and the prune runs each Sunday. The times keep the database backup (02:30), the media backup (03:00), the prune (05:00) and the check (06:00) apart.
- **Network**: a separate egress policy for each of the database pods and the K8up job pods, as policy `pixelfed-db-api-egress` already does, so each policy has one type and one reason. The namespace default gives CoreDNS.
- **`immediate: true`** on the `ScheduledBackup`: the first base backup starts at the first sync, so the window opens at once.

## Alternatives Rejected

- **K8up with a pre-backup `pg_dump` for the database**: rejected. It needs a custom command in a pod, it gives one point each day with no point-in-time recovery, and it is own orchestration where a standard operator tool exists. The homelab repository gives no CloudNativePG claim a K8up annotation for the same reason: a file copy of a running database is not consistent.
- **The in-tree `barmanObjectStore` of the Cluster**: rejected. CloudNativePG 1.32.0 removes it.
- **A Longhorn backup target for the media claim**: rejected. A Longhorn target is one setting for the whole cluster, with no bucket or key for this namespace, so it would bypass the tenant bucket and its quota; K8up is installed and gives each namespace its own repository.
- **The restic password from the keyring of a workstation** (`devops k8s push-secrets`, as the homelab repository does for its own namespaces): rejected. This repository generates its secrets in the cluster, and a workstation step would need a person.
- **Add `Egress` to the existing policy `pixelfed-db`**: rejected. A separate policy for the new peer reads and changes on its own, and each reason sits with its rule.
- **Wait for a person to answer the "Suspected block"**: rejected. Its premise is gone, and the open choices (tool, retention, times) have a documented best practice.

## Risks

- The `plugins` entry changes the pod template of the single database instance, so the operator restarts it once at the first sync. Pixelfed has no database for about a minute and retries.
- The check of this change proves the manifests, not the key: a wrong key shows as a failed first `Backup`, which the tasks check live.

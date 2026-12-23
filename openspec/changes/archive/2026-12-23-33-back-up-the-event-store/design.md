# Design

## Context

`proposal.md` gives the motivation and `specs/event-store-backup/spec.md` the required behavior. The media backup of Pixelfed (`k8s/pixelfed/backup.yaml`, #34) gives the pattern of the manifests.

## Goals / Non-Goals

**Goals:**
- Keep a consistent copy of the store outside the cluster each day, and delete each copy outside the retention.
- Prove each month that a copy restores.

**Non-Goals:**
- A backup-age alert. The alerts `WorkloadBackupMissing` and `BackupRestoreTestStale` of dan-petty/homelab select each namespace with a K8up Schedule.
- A backup of the Compose stack. The cluster is the only hosted deployment.

## Decisions

- **`sqlite3.Connection.backup` in the service image.** The store is in WAL mode. The online backup API gives a consistent copy while the service writes, and the image needs no other binary. The command reads `EVENT_DB_PATH` from `src/settings.py`. It opens the store with `mode=rw`, so a missing store is an error and not a new empty file.
  - Rejected: a file copy of the claim. It can hold a torn page or miss the WAL file.
  - Rejected: `VACUUM INTO`. It can change rowids, and the stream uses them (`ARCHITECTURE.md`).
  - Rejected: the `sqlite3` command line tool. The image does not have it.
  - Rejected: the Python code inside the annotation, as in dan-petty/homelab. No test can import it, and the store path gets a second source.
- **Copy to a file, then to stdout.** The first byte goes out only after the copy is complete, so an error of the copy gives no partial output. The memory does not grow with the store.
- **Retention 7 daily, 4 weekly, 3 monthly.** The owner limits each backup to 7 daily, 4 weekly, 3 monthly, 4 quarterly and 1 annual copies (2026-12-23). The issue asked for 6 monthly copies, which is above the limit. No quarterly or annual level is added.
- **Daily prune.** A weekly prune lets up to 13 daily snapshots stay. dan-petty/homelab#2083 uses a daily prune for the same reason.
- **The jobs run as user 1001.** A `Restore` writes into the claim of the `event-stream` container, which runs as this user.
- **The monthly restore test uses `restore-volume.py`.** The program already checks an SQLite record. `policy/restore_test.rego` fails for a Schedule with no such test.
- **Restore beside the store, then rename.** The restored file has another name than the store, so K8up overwrites nothing. A one-off pod checks the file and renames the old store with its `-wal` and `-shm` files.
  - Rejected: a copy over `events.db`. An old WAL file makes a new database corrupt (https://www.sqlite.org/howtocorrupt.html, section 1.4).

## Risks / Trade-offs

- [The annotation goes live before the image that holds the command] → Argo CD Image Updater writes the new digest to the live Application about 2 minutes after the image push. A backup that runs before the update fails. The follow-up starts the first backup only after the update.
- [A lost restic password makes each snapshot unreadable] → the secret store keeps the value with `IfNotExists` and `deletionPolicy: None`, and a person keeps a copy outside the cluster.
- [The command runs in the container of the service] → it uses about 39 MiB. The container uses at most 89 MiB of its limit of 173 MiB.

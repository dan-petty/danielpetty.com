# Design

## Decisions

- Copy the programs of dan-petty/homelab#1554 into `k8s/backup/restore-test/`, the same path, so a later change of one copy ports to the other.
- Run each test in the namespace of its source, because the `ObjectStore` and the K8up repository read the Secrets of that namespace.
- Restore the volume with restic into an `emptyDir` in one pod, as the claim is ReadWriteOnce and a second pod would wait for it.
- Name the CronJobs `k8up-restore-test` and `pixelfed-db-restore-test`: the alert selects the ending `-restore-test`.
- Check the file `/data/pixelfed-storage/oauth-private.key` for the volume, because K8up reads the claim at `/data/<claim>` and the key is a file that the Pixelfed install always writes.
- Check a row in `users` for the database.

## Rejected alternatives

- A K8up `Restore` with a reader pod: two pods, a Role that creates claims and pods, and no record check.
- The K8up `check` only: it reads the structure of the repository and no record.
- A restore into the live Cluster: it can replace live data.
- Wait for dan-petty/homelab to share the programs: the programs are generic and a copy needs no merged code.

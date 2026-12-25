## Context

The prune of each repository starts each day at 05:00 UTC and ends in less than 30 s. `restic prune` takes an exclusive lock. A test with no lock does not stop a prune, and a prune does not see the test, so a prune can delete a pack that the test still reads. The test then fails with no damage to the repository.

## Decisions

- Keep the test and the prune apart by time, and check it in `policy/restore_test.rego`. A test starts 14 h or more after the start of the prune, so a prune that runs late has ended. `startingDeadlineSeconds` (7 h) and `activeDeadlineSeconds` (1 h) end before the next prune.
- Rejected: 06:30 UTC with `--no-lock`. A prune that runs late can still run then, and a missed start could run up to 24 h later, at the time of the next prune.
- Rejected: a key that can also write below `locks/`. Such a key can delete the locks of a running backup or prune, and the tests need no lock.
- Give the scratch Cluster its own `ObjectStore`. The plugin reads the key from the `ObjectStore`, so one object cannot serve the writer and the test.
- The new store repeats the path of its source. The policy fails when no Cluster writes that path, so a test cannot pass on an old copy.
- This repository holds the two `ExternalSecret` objects. The AppProject of the tenant admits the kind, and SecretStore `store` of each namespace reads the secret store.
- Rejected: the `ExternalSecret` objects in dan-petty/homelab. Its Applications would then need namespace `danielpetty-com` as a destination, which has no limit by kind.
- Rejected: the S3 identities in this repository. The SeaweedFS operator reads its objects only in namespace `object-store`, and the AppProject of the tenant admits only its own namespaces.

## Risks / Trade-offs

- The key comes from another repository. When it is missing, the `ExternalSecret` is not Ready, and Argo CD shows the Application as Degraded at once.
- When the cluster is down for more than 7 h after a start time, Kubernetes skips the test of that month. The alert fires, and an agent runs the test by hand.

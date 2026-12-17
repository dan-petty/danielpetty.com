# Design

## Decisions

- Set the exclusion in the `PodConfig`, because `Schedule` `pixelfed-storage` and each one-off job that names `pixelfed-backup` read it.
- The pattern `/data/*/lost+found` matches one directory level, so it names only the root of each claim.

## Rejected alternatives

- Run the job as root to read `lost+found`: the `PodConfig` sets `runAsNonRoot`, and the directory holds no data of a workload.
- The pattern `lost+found`: restic would leave out each directory with this name, also a directory of the media.

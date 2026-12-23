## Context

K8up runs `restic forget --prune` with the retention of the Schedule only when the prune job runs.

## Decisions

- Change the prune time only. The retention of 7 daily and 4 weekly copies is correct.
- Keep the check at one time each week. It reads the repository and removes nothing.

## Risks / Trade-offs

- A prune holds the exclusive lock of the repository. The backup runs 2 hours before it, and K8up waits for the other jobs of a repository.

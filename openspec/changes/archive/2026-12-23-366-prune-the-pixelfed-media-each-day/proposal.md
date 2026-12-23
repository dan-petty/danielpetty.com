# Prune the Pixelfed media backup each day

## Why

`Schedule` `pixelfed-storage` makes a backup each day and prunes each Sunday. Between two prunes, the repository holds more than the 7 daily copies of its retention. The other K8up schedules of the cluster prune each day.

## What Changes

- The prune of `Schedule` `pixelfed-storage` runs each day at 05:00. The retention values stay.
- `README.md` says that the prune runs each day.

## Capabilities

### Modified Capabilities

- `pixelfed-backup`: the prune of the media runs each day, not each week.

## Impact

`k8s/pixelfed/backup.yaml` and `README.md`. The first prune after the deploy removes the snapshots that are over the retention.

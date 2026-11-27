# Design

## Decisions
- Renew the one entry for 3 days, to 2026-11-30, with the same `id` and `paths`. The scope of the entry stays the four rendered files.
- The `statement` names #115, because the entry needs an open tracking issue, and #31 is closed.

## Rejected alternatives
- Set `readOnlyRootFilesystem: true` in this change: rejected. The startup of the image writes into `/etc` (`05-templating.sh`), and the setup Job writes below `/var/www/public`. The fix needs volumes for each written path and a live test of each pod, which is #115.
- An `expired_at` after 2026-12-07: rejected. A longer entry is the decision of the owner.
- Remove the entry and accept a failed check until #115 merges: rejected. Each pull request of the repository then fails the K8s check.

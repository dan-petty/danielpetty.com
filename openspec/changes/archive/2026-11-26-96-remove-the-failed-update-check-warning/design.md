# Design

## Decisions
- The warning is off with the setting that Pixelfed gives for this case. The check itself has no off switch in 0.15.2: `SoftwareUpdateService::get` reads only `instance.software-update.disable_failed_warning`.
- Renovate stays the one source of updates. The README says so, because the admin page then always shows the version as the latest.

## Rejected alternatives
- Public egress on TCP 443 for the Pixelfed pods, so that the check works: rejected. A NetworkPolicy selects addresses and not host names, so the rule would open each public address to the web container, the worker and the scheduler. The check gives no update: Renovate changes the image pin.
- No change, and the owner ignores the warning: rejected. A warning that is always on hides a new warning on the same page.

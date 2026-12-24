## Context

Barman has a recovery window or a number of backups as its retention. The `ObjectStore` accepts only a recovery window, in days, weeks or months. Barman has no weekly or monthly level.

## Decisions

- Set the window to 6 days. The newest backup before the window stays also, so one backup each day gives 7.
- Rejected: a window of 7 days (`7d` or `1w`). The code of Barman keeps 8 daily backups with it.
- Rejected: weekly or monthly copies with a second tool. The limit is a maximum, so no other level is necessary.

## Risks / Trade-offs

- A fault that a person finds after 7 days has no restore from this store. `README.md` tells the operator to start the restore less than 6 days after a bad migration.
- For a maximum of 30 minutes after each backup, the store can hold 8 base backups. The next cycle of the plugin deletes the oldest one.
- The deletion cannot be undone. The merge by a person approves it, and the check after the merge proves that the newest backup is complete.
- When the backups stop, the plugin still deletes no backup that a restore in the window needs. The newest completed backup always stays.

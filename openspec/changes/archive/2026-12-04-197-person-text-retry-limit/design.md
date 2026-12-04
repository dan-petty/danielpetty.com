# Design

## Decisions

- Copy the template sentence and the template file as they are. A copy keeps Copier from finding a conflict on the next update.
- Prove the revoke with a count of the keys with the name `client-check` and `revoked = false`. The command prints one number and no key value, so an agent sees no secret. The check reads the table, so it does not rely on the same Passport call that did the revoke.
- On a count above 0, run one revoke command that sets `revoked` for each key of that name, count again, and stop when the count is not 0. This is the 1 retry of Agent Steps in SECURITY.md of dan-petty/devops-cli.
- Write "a second agent in a separate session" in each place that names the second agent, so no text leaves the second agent unnamed.

## Rejected alternatives

- Keep "at most 2 attempts": it means 1 retry, but the template and SECURITY.md say "1 retry", and one wording keeps the files equal.
- Delete the test key row: a delete removes the audit record, and a revoke keeps it.

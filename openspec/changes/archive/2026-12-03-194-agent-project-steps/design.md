# Design

## Decisions

- Copy the template text of `AGENTS.md` and `openspec/config.yaml` now. Copier then finds the same text on the next update.
- Make the test key with `createToken` and revoke it in the same command. This prints 0 characters of the key, so an agent never sees a secret value. The old step made a key in the browser, which needed the login of a person and left a key to delete.
- Keep the upload of a photo and the `curl` check of an old key with a person. The first needs the login of the account. The second needs a key value, and no agent sees a key value.
- Add one requirement for the limit (2 attempts) and the review (one comment of a second agent), so each live-host scenario shares one rule.
- Give the live checks of the change 109 to an agent. The switchover is reversible (a second switchover moves the primary back), so a review after the action is enough.

## Rejected alternatives

- Keep the browser step for the key: it needs a person only for a login, and a command does the same.
- Let an agent upload a photo with a key: the agent would see the key.
- Wait for the Copier update: the old sentences stay in force until Renovate opens its pull request.

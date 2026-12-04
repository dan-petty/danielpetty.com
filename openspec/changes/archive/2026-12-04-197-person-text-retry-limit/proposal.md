# Proposal: #197

## Why

Pull request #196 gave the project steps of the instructions to agents. A review of the merged text found these defects:

- The person sentence of `AGENTS.md` differs from the sentence of the template `AGENTS.md.j2` of dan-petty/devops-cli (dan-petty/devops-cli#8322). The body of #196 says that a person keeps the login at a provider, but the text does not say it.
- `openspec/config.yaml` differs from `templates/repository/openspec/config.yaml` of dan-petty/github-workflows (dan-petty/github-workflows#160). It says "2 failed retries", and the limit is 1 retry (Agent Steps in SECURITY.md of dan-petty/devops-cli).
- The spec `pixelfed-settings` and the open change `109-run-two-instances-of-the-pixelfed` say "at most 2 attempts" and "fails twice". They name "a second agent" with no session rule.
- The last live-host step of `README.md` revokes a test key, but no command proves that the revoke ran.

## What Changes

- Replace the person sentence of `AGENTS.md` with the sentence of the template (fixes the text of #196, line `AGENTS.md:22`).
- Replace `openspec/config.yaml` with the template file (fixes the text of #196). The Copier answers file needs no edit: it holds the template version, and the next Copier update sets it.
- Set the limit to 1 retry in the spec `pixelfed-settings` and in the change 109, and name the second agent as "a second agent in a separate session" in each place.
- In `README.md`, add a count command that prints only the number of keys named `client-check` that are not revoked, and the rule: the count is 0; on another number the agent runs the revoke one more time, counts again, and when the count is not 0 stops and files the item.
- The change fits one pull request.

## Capabilities

### Modified Capabilities

- `pixelfed-settings`: the limit and the review of the live-host checks, and the proof of the revoke of the test key.

## Impact

- No code and no manifest changes. The live host is not touched by this change.
- A later Copier update finds the template text and no conflict.

## Feasibility

- The table `oauth_access_tokens` holds the columns `name` and `revoked` (Laravel Passport migration). `DB::table(...)` is the same call style as the existing `DB::table("oauth_clients")` check of the spec.
- The count command is not run on the live host by this change. The first agent run of the live-host steps proves it.

# Proposal: #194

## Why

The owner decided on 2026-12-03 that an agent does each project management step that a command can do (#194). `AGENTS.md` says "Only a person merges pull requests." and `openspec/config.yaml` gives a person the first line of context and each check that "only a person can run". Both texts come from templates. `README.md` and the spec `pixelfed-settings` give the live-host steps after the merge to a person, and the open change `109-run-two-instances-of-the-pixelfed` gives its two live criteria to a person. The stated reason is that the job pod holds no cluster token. That reason limits one job pod and is no rule for an agent session that holds the cluster context.

## What Changes

- Replace the sentence "Only a person merges pull requests." in `AGENTS.md` with the sentence of the template `AGENTS.md.j2` of dan-petty/devops-cli. A person keeps the merge, a secret value that an agent would see, and work on hardware.
- Replace `openspec/config.yaml` with the file of `templates/repository/openspec/config.yaml` of dan-petty/github-workflows. Both files are template-owned, and a Copier update brings the same text later.
- In `README.md`, give the live-host OAuth client steps to an agent, with at most 1 retry for each command and a comparison by a second agent. The last step makes a test key with `createToken`, prints the client id only and revokes the key, so no agent sees a key value and no key stays. Add the reason that a person types the `GITHUB_TOKEN` value.
- In the spec `pixelfed-settings`, name an agent as the runner of the live-host checks, keep the upload of a photo and the `curl` check with a key from before the steps with a person (the login and the key value are secrets), and add one requirement for the limit and the review of the live-host checks.
- In the open change `109-run-two-instances-of-the-pixelfed`, give the live checks and the switchover to an agent with at most 2 attempts and a comparison by a second agent. The two criteria "Pending person" become criteria of group 1.
- The change fits one pull request.

## Capabilities

### Modified Capabilities

- `pixelfed-settings`: the runner of five live-host scenarios, the upload requirement, and one added requirement for the review of live-host checks.

## Impact

- A later plan of this repository gives an agent each check that a command can do.
- The Portfolio step of `README.md` (a login of the account in the browser) and the person-typed `GITHUB_TOKEN` stay with a person.

## Feasibility

- The class `App\Models\User` of Pixelfed uses `Laravel\Passport\HasApiTokens` (`app/Models/User.php:18` and `:142` on the branch `dev` of pixelfed/pixelfed). That trait gives `createToken`, which returns a result that holds the token model with `client_id` and `revoke()`.
- The command of the last live-host step is not run on the live host by this change. The first agent run of the step, with the review of a second agent, proves it.
- `git ls-remote` of dan-petty/danielpetty.com on 2026-12-03 shows no branch that holds this item.
- Issue #109 is closed as completed, and the revert #131 restored `instances: 1` in `k8s/pixelfed/cluster.yaml`. The change folder 109 stays open, and this change edits its wording only.

## Existing Tool Considered

Copier (MIT) renders the template files. Laravel Passport (MIT) gives `createToken` and `revoke`, and `kubectl` runs the command. The change builds no code and deletes no internal code.

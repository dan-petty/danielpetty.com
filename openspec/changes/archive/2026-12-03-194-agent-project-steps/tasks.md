# Tasks

## 1. Give the project steps to agents

Kind: documents.

- [x] 1.1 Replace the merge sentence of `AGENTS.md` and the file `openspec/config.yaml` with the template text
  - Verification: `$ git grep -n -i -E "manual check|a person writes|only a person can run" -- AGENTS.md openspec/config.yaml` prints nothing
- [x] 1.2 Give the live-host steps of `README.md` to an agent, and give the reason for the person-typed token
  - Verification: `$ git grep -n -E "the owner makes one key|Delete that key" README.md` prints nothing
- [x] 1.3 Name an agent as the runner in the five live-host scenarios, keep the upload with a person, and add the requirement for the limit and the review
  - Verification: `$ uv run devops openspec check` passes
- [x] 1.4 Give the live checks and the switchover of the change 109 to an agent
  - Verification: `$ git grep -n -E "Pending person|manual check|by hand|A person" -- openspec/changes/109-run-two-instances-of-the-pixelfed` prints only the rejected alternative "by hand in a pod template"

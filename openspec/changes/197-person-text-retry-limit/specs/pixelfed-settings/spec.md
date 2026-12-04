## MODIFIED Requirements

### Requirement: An agent runs and reviews each live-host check
After the merge, an agent SHALL run each live-host check of this spec, with at most 1 retry for each check. A second agent in a separate session SHALL compare the output with the THEN lines of the scenario and post one comment. When the retry fails, the first agent MUST stop and comment the evidence.

#### Scenario: A live-host check fails twice
- **WHEN** a live-host check of this spec fails and its 1 retry fails
- **THEN** the first agent makes no second retry, and the item holds one comment with the output of both runs

## ADDED Requirements

### Requirement: The revoke of the test key is proved
After the live-host steps, the count of keys with the name `client-check` that are not revoked MUST be 0, and an agent SHALL run a command that prints only that count.

#### Scenario: The revoke of the test key is proved
- **WHEN** an agent runs the count command of `README.md`, which prints only the count of keys with the name `client-check` that are not revoked
- **THEN** the command prints `0`

#### Scenario: The count is not 0
- **WHEN** the count command prints a number above 0
- **THEN** the agent runs the revoke command of `README.md` one more time and the count command again, and when the second count is not 0 it stops, files the item and makes no third revoke

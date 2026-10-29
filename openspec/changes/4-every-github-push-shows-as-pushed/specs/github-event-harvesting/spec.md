## Purpose
Defines how the event-stream service parses GitHub public Events API payloads into activity items for the personal timeline feed.

## ADDED Requirements

### Requirement: push-event-title-without-commits
The harvester SHALL build a PushEvent title using only the repository name and branch ref, without a commit count, when the payload has no commits array.

#### Scenario: push without commits field
- **WHEN** a PushEvent payload contains ref 'refs/heads/main' and head 'abc1234' but no commits key
- **THEN** the title is 'Pushed to dan-petty/devops-cli (main)', the url is 'https://github.com/dan-petty/devops-cli/commit/abc1234', and the content is 'Code updates pushed.'

### Requirement: pull-request-event-harvesting
The harvester SHALL map a PullRequestEvent with action opened or merged to an activity item titled with the action verb and PR number, linking to the PR page.

#### Scenario: merged pull request
- **WHEN** a PullRequestEvent has action 'merged', number 42, and repo 'dan-petty/devops-cli'
- **THEN** the title is 'Merged pull request #42 in dan-petty/devops-cli' and the url is 'https://github.com/dan-petty/devops-cli/pull/42'

#### Scenario: opened pull request
- **WHEN** a PullRequestEvent has action 'opened', number 7, and repo 'dan-petty/devops-cli'
- **THEN** the title is 'Opened pull request #7 in dan-petty/devops-cli' and the url is 'https://github.com/dan-petty/devops-cli/pull/7'

### Requirement: pull-request-action-filtering
The harvester SHALL skip a PullRequestEvent whose action is not opened or merged by returning None from the parse function.

#### Scenario: labeled action is skipped
- **WHEN** a PullRequestEvent has action 'labeled'
- **THEN** _parse_github_event returns None

## ADDED Requirements

### Requirement: A merged pull request has its real title
The harvester SHALL set the title of a merged pull request from one GitHub search for the latest merged public pull requests of the user, and SHALL send at most one search for each harvest. When the search fails or does not hold the pull request, a stored item SHALL keep its title, and a new item SHALL get its number and its repository as the title. A failed search SHALL add 1 to `event_stream_harvest_failures_total` and SHALL NOT stop the harvest.

#### Scenario: The search holds the pull request
- **WHEN** a harvest reads a merged pull request, and the search gives its title
- **THEN** the item has this title, and its text holds the number and the repository

#### Scenario: The search fails
- **WHEN** GitHub refuses the search, and the store holds one of two merged pull requests with its real title
- **THEN** the stored title stays, the new item has its number as the title, and the failure counter goes up by 1

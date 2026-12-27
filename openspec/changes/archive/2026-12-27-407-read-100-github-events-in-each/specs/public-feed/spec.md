## ADDED Requirements

### Requirement: The harvest reads 100 GitHub events in one request
A harvest of the GitHub source SHALL send one GET request for the public events of the configured GitHub user, with the query parameter `per_page=100` and no other query parameter. The harvest SHALL store each event of the answer that maps to an item.

#### Scenario: The request carries the page size
- **WHEN** a test harvests the GitHub source with an `httpx2.MockTransport` that records the request URL and answers 200 with an empty JSON list
- **THEN** the harvest sends one request, whose URL is `https://api.github.com/users/dan-petty/events/public?per_page=100`
- **AND** the request has no other query parameter

#### Scenario: A failed harvest sends one request
- **WHEN** a test harvests the GitHub source with an `httpx2.MockTransport` that records the request URL and answers 500
- **THEN** the harvest sends one request, with the query parameter `per_page=100`, and stores no item

### Requirement: A merge inside the first 100 events reaches the store
The harvest SHALL store each merged pull request and each release that the answer holds, at any position of the answer, with the tag that names its type.

#### Scenario: A merge at position 60
- **WHEN** a test harvests the GitHub source with an `httpx2.MockTransport` that answers 100 events, and the event at position 60 is a `PullRequestEvent` with the action `merged`
- **THEN** the store holds the item of that event, with the tag `pr-merged`

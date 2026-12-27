# public-feed Specification

## Purpose

What an anonymous reader gets from `/feed.json` of the event stream: which items, which fields, which addresses and which response headers. The full list of the activity is not part of this feed.

## Requirements

### Requirement: The public feed is an allow list of open source work
`/feed.json` SHALL give only items of the source `github` whose type tag is `pr-merged` or `release`, newest first. It SHALL give no item older than 14 days and at most 50 items, and the filter SHALL apply before the limit.

#### Scenario: Other items are absent
- **WHEN** the store holds a merged pull request, a release, a push, an opened pull request, an unknown type, a note, a blog post, a photo and an unknown source, and a note has the tag `pr-merged`
- **THEN** the feed holds only the merged pull request and the release of the source `github`

#### Scenario: Old items are absent
- **WHEN** the store holds a merged pull request that is 14 days and 1 minute old, and one that is 13 days and 23 hours old
- **THEN** the feed holds only the newer item

#### Scenario: Refused items do not use the limit
- **WHEN** the store holds 60 pushes and 60 older merged pull requests
- **THEN** the feed holds the 50 newest merged pull requests

### Requirement: An item of the public feed shows only public fields
Each item SHALL have only the fields `id`, `url`, `title`, `content_text`, `date_published` and `tags`. `content_text` SHALL be equal to the title. `date_published` SHALL be the UTC date with the time `00:00:00Z`.

#### Scenario: The fields of a release
- **WHEN** the store holds a release with a text and a time of day
- **THEN** its item has the six fields, and the response does not hold the text or the time

### Requirement: Each GitHub item has a type tag
The harvester SHALL give each GitHub item the repository and one type as tags: `push`, `pr-opened`, `pr-merged` or `release`. A later harvest of a stored item SHALL update its tags.

#### Scenario: The type of each event
- **WHEN** the harvester maps a push, an opened pull request, a merged pull request and a release
- **THEN** the last tag of each item is its type, after the name of the repository

### Requirement: A merged pull request has its real title
The harvester SHALL set the title of a merged pull request from one GitHub search for the latest merged public pull requests of the user, and SHALL send at most one search for each harvest. When the search fails or does not hold the pull request, a stored item SHALL keep its title, and a new item SHALL get its number and its repository as the title. A failed search SHALL add 1 to `event_stream_harvest_failures_total` and SHALL NOT stop the harvest.

#### Scenario: The search holds the pull request
- **WHEN** a harvest reads a merged pull request, and the search gives its title
- **THEN** the item has this title, and its text holds the number and the repository

#### Scenario: The search fails
- **WHEN** GitHub refuses the search, and the store holds one of two merged pull requests with its real title
- **THEN** the stored title stays, the new item has its number as the title, and the failure counter goes up by 1

### Requirement: The addresses of the feed are settings
`home_page_url` SHALL be `SITE_URL`, and `feed_url` SHALL be `FEED_URL`. Without a value, each SHALL come from `APP_DOMAIN`. When both have a value, the response SHALL NOT hold `APP_DOMAIN`.

#### Scenario: Both settings have a value
- **WHEN** `APP_DOMAIN`, `SITE_URL` and `FEED_URL` name three different hosts and a test reads the feed
- **THEN** the feed shows the two addresses, and the body and the headers do not hold `APP_DOMAIN`

#### Scenario: No setting has a value
- **WHEN** only `APP_DOMAIN` has a value
- **THEN** the addresses are `https://<APP_DOMAIN>/` and `https://<APP_DOMAIN>/feed.json`

### Requirement: Only the feed is open to other origins
`/feed.json` SHALL send `Cache-Control: public, max-age=300` and `Access-Control-Allow-Origin: *`. No other route SHALL send `Access-Control-Allow-Origin`.

#### Scenario: The headers of the routes
- **WHEN** a page of another origin sends a GET request to `/feed.json`, `/`, `/api/activities`, the actor, the outbox, NodeInfo and `/readyz`
- **THEN** only the response of `/feed.json` has the two headers

### Requirement: The private site keeps the full list
`/api/activities` SHALL give each item with its text and its time, also when the feed leaves the item out.

#### Scenario: The list of the timeline page
- **WHEN** the store holds a push, a note and a merged pull request that is 30 days old
- **THEN** `/api/activities` gives the three items with all their fields

### Requirement: The feed is the only public route
The render of `k8s/` SHALL hold one route on the Gateway `public`. The route SHALL serve only the host `api.danielpetty.com` and SHALL have one rule: the method `GET` and the exact path `/feed.json`, to `event-stream:8000`, with no filter. Only the pods of the Gateway `public` and of the private ingress controller SHALL reach the HTTP port of the event stream.

#### Scenario: A wider route fails the check
- **WHEN** a public route has a path prefix, a second path, no method, another method, no match, no rule, a filter, another backend or another host, and `make k8s-policy` runs
- **THEN** the command fails and names the route

#### Scenario: Another path has no public answer
- **WHEN** a request for `/`, `/docs`, `/openapi.json`, `/readyz` or `/api/activities` reaches the Gateway with the host `api.danielpetty.com`
- **THEN** the Gateway answers 404, and the event stream gets no request

### Requirement: The public route has its own limits
An `AgentgatewayPolicy` SHALL limit the route on each proxy replica: 1 request a second with a burst of 29 for each client, 10 requests a second with a burst of 20 for all clients, a request body of 1 KiB and 5 seconds to the response headers. The policy SHALL name only the route and set nothing else. It SHALL be the only `AgentgatewayPolicy` of the render of `k8s/`, because such a policy can also change the path of a request.

#### Scenario: A policy that can change the request fails the check
- **WHEN** the policy of the public route sets a transformation, or the render has a second `AgentgatewayPolicy` with any target or namespace, and `make k8s-policy` runs
- **THEN** the command fails and names the route

#### Scenario: A route with no limits fails the check
- **WHEN** the render holds a public route that no `AgentgatewayPolicy` names, a policy of another namespace, or a policy that lacks one of the limits, and `make k8s-policy` runs
- **THEN** the command fails and names the route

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

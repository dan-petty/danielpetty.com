# Proposal: #405

## Why

The feed and the front page show each merged pull request as "Merged pull request #30" (#405). A visitor cannot see what the work is. The public GitHub events hold no title of a pull request.

## What Changes

- Each harvest that finds a merge sends one GitHub search and writes the real titles.
- A stored title stays when the search fails or does not hold the pull request.
- The text of the item keeps the number and the repository for the timeline page.

## Capabilities

- Modified: `public-feed`

## Impact

- At most one more GitHub request for each harvest, thus one in 5 minutes. The search limit is 10 requests in a minute without a token.
- The search has the filter `is:public`, so no title of a private pull request gets into the store.

## Feasibility

On 2026-12-27 one search with `author:dan-petty` gave the title of each of the 50 items of the live feed. The same search with `user:` or `involves:` gave 42, because the pull requests of bots fill the result.

## Existing Tool Considered

The GitHub search API and the HTTP client that the harvester has already. One request for each pull request also gives the title, but it needs up to 30 requests for a harvest.

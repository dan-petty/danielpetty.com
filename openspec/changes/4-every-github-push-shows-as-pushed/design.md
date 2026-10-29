# Design

## Decisions

- **Remove the commit count from the push title entirely.**: The public Events API no longer sends a `commits` array. Keeping the count would always show 0, which is misleading.
- **Process only `opened` and `merged` PullRequestEvent actions.**: These two actions represent meaningful state transitions. Actions like `labeled` and `reopened` add noise to a personal activity feed.
- **Use the PR number in the title instead of a PR title.**: The trimmed `pull_request` object in the Events API has no title field. The number is always present.
- **Keep the fallback body 'Code updates pushed.' for push events.**: Without commit messages, there is no richer content to display. The fallback is already defined in the current code.

## Rejected alternatives

- **Keep the commit count in the push title with a fallback of 0.**: The API no longer sends `commits`. The count is always 0. The title 'Pushed 0 commits' is factually wrong and misleading.
- **Process all PullRequestEvent actions.**: Actions like `labeled`, `closed`, and `reopened` do not represent a meaningful state change for a personal timeline. They add noise.
- **Use the PR title from the payload in the activity item title.**: The trimmed `pull_request` object in the Events API response contains only `id`, `number`, `url`, `base`, and `head`. There is no title field.

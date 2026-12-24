# Design

## Decisions

- **One feed, with the address that the plan fixes.** The public address will be `/feed.json` on its own host. The private site does not read the feed, so the route itself becomes the public feed.
- **Allow list in the query.** The query asks for the source `github` and for a type tag of `pr-merged` or `release`. A new source or a new type stays out until a change adds it. The caller of a note selects its tags, so the source check is necessary beside the type check.
- **Type as a tag.** The type is the last tag, after the repository, so the order of the present tags does not change. A page can filter by tag and does not read the title.
- **The upsert writes the tags.** A harvest gives the type to the stored items that the GitHub answer still holds. An older stored item has no type, so it stays out of the feed. The feed fills with each new merge, with no migration.
- **Maximum age of 14 days.** The harvester never checks a stored repository again. The age limit removes the name of a repository that becomes private. The README has a command that removes the rows at once.
- **A date at midnight UTC.** The exact times of merges show the working hours of a person. RFC 3339 needs a time, so the time is `00:00:00Z`. The order of the items stays by the exact time.
- **`content_text` repeats the title.** JSON Feed 1.1 requires a content field, and the timeline page names the feed as a JSON Feed for feed readers. The title is in the item in each case, so the field publishes nothing more.

## Rejected alternatives

- **A deny list that drops notes.** It publishes each future source with no decision.
- **An item with no content field.** It is not a valid JSON Feed, so a feed reader can refuse it.
- **A second route for the full feed.** No page reads the full feed, and `/api/activities` gives the same items with more fields.
- **A new column for the type.** It needs a migration of the stored database. The tags hold the same fact.
- **A check of each repository on each harvest.** It costs one more GitHub request for each repository, and the age limit covers the case.

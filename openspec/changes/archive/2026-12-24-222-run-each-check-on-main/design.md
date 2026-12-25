# Design

## Decisions

- **Run the three jobs on each event.** This is the default of GitHub Actions. The push run checks the merged commit at once.
- **Allow no skip of the three jobs.** `allowed-skips` names only the jobs with a filter on the event or the branch. The three jobs have no filter, so a skip is an error.
- **Leave the archived design of #147 as it is.** It records the decision of its date, when the repository was private.

## Rejected alternatives

- **Keep the skip and correct only the comment.** The cost reason does not hold, and `main` stays with no check of each merged commit.
- **A strict required status check.** Each merge then makes each open pull request out of date, and each one needs an update and a new run before its merge.
- **A dependency of the publish job on the three jobs.** The image does not hold the manifests, the Compose file or the gallery page, so their checks say nothing about the image.

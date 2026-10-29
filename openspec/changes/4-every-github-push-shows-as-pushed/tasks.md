# Tasks

## 1. Fix PushEvent parsing and update push test fixtures

Reads: None.. Changes: None..

- [ ] 1.1 Write a test that passes a PushEvent fixture with `ref`, `head`, and no `commits` key to `_parse_github_event`. Assert the title is 'Pushed to dan-petty/devops-cli (main)', the url is 'https://github.com/dan-petty/devops-cli/commit/abc1234', and the content is 'Code updates pushed.', and verify that `uv run pytest services/event-stream/tests/test_store_and_harvester.py -v -k push` fails on the base
- [ ] 1.2 In `_parse_github_push`, remove the `commits` read and `commit_count` calculation. Build the title as `f"Pushed to {repo} ({ref})"`. Set content to the constant string 'Code updates pushed.'. Keep the existing `head`-based URL construction., and verify that `uv run pytest services/event-stream/tests/test_store_and_harvester.py -v -k push` passes
- [ ] 1.3 No documentation change in this group., run `uv run devops docs generate --sync-readme`, and verify that `uv run devops ci docs` passes

## 2. Add PullRequestEvent parsing and tests

Reads: None.. Changes: None..

- [ ] 2.1 Write three tests: (1) a PullRequestEvent with action `merged`, number 42, repo `dan-petty/devops-cli` produces title 'Merged pull request #42 in dan-petty/devops-cli' and url 'https://github.com/dan-petty/devops-cli/pull/42'; (2) action `opened`, number 7 produces title 'Opened pull request #7 in dan-petty/devops-cli' and url 'https://github.com/dan-petty/devops-cli/pull/7'; (3) action `labeled` causes `_parse_github_event` to return None., and verify that `uv run pytest services/event-stream/tests/test_store_and_harvester.py -v -k pull` fails on the base
- [ ] 2.2 Add a `_parse_github_pull_request(event)` function. Read `action` from the payload. If action is not `opened` or `merged`, return None. Build the title as `f"{verb} pull request #{number} in {repo}"` where verb is 'Opened' or 'Merged'. Build the url as `f"https://github.com/{repo}/pull/{number}"`. Set content to 'Pull request activity.' Add a branch in `_parse_github_event` for type `PullRequestEvent` that calls this function., and verify that `uv run pytest services/event-stream/tests/test_store_and_harvester.py -v -k pull` passes
- [ ] 2.3 No documentation change in this group., run `uv run devops docs generate --sync-readme`, and verify that `uv run devops ci docs` passes

## 3. Update documentation to list PullRequestEvent

Reads: None.. Changes: None..

- [ ] 3.1 Run `grep -c 'PullRequestEvent' README.md ARCHITECTURE.md services/event-stream/README.md` and confirm each file has at least one match., and verify that `grep -c 'PullRequestEvent' README.md ARCHITECTURE.md services/event-stream/README.md` fails on the base
- [ ] 3.2 In `README.md` line 13, the existing text already mentions pull requests; confirm it is accurate. In `ARCHITECTURE.md` section 3 (line 84), add `PullRequestEvent` (action, PR number, repository) to the Events Tracked list. In `services/event-stream/README.md` Features section, add pull requests to the Activity Harvester bullet., and verify that `grep -c 'PullRequestEvent' README.md ARCHITECTURE.md services/event-stream/README.md` passes
- [ ] 3.3 README.md, ARCHITECTURE.md, services/event-stream/README.md, run `uv run devops docs generate --sync-readme`, and verify that `uv run devops ci docs` passes

## Workflow follow-up

- Pending a person: review the diff in tuicr (tuicr -r <base>..HEAD).

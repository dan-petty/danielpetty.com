# Tasks

## 1. Set the repo and regenerate

Kind: other. Changes: `k8s/event-stream/dashboard.toml`, `k8s/pixelfed/dashboard.toml`, `k8s/event-stream/event-stream.json`, `k8s/pixelfed/pixelfed.json`.

- [x] 1.1 Set `repo = "danielpetty.com"` in both specs and run the generator for each. Both JSON files hold the tags `danielpetty.com` and `slo` and one link by tag.
  - Verification: `$ make dashboards-check`

## Workflow follow-up

- After the merge and the sync, an agent opens both dashboards in Grafana and checks that each lists the other through the link `danielpetty.com dashboards`. The agent posts the result on #265. When a check fails, the agent stops, comments the output on the issue and tries again at most 1 time. To roll back, revert the merge commit in a new pull request.

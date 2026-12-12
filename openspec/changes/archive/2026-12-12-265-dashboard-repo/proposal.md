# Proposal: #265

## Why

The dashboards `event-stream` and `pixelfed` have the tags `sre`, `service` and `generated`, and no link to another dashboard. They are the only 2 dashboards of the Grafana folder `dan-petty/danielpetty.com`, so a reader of one cannot move to the other, and a dashboard that this repository adds later does not show in them (#265). The optional field `repo` of the Service dashboard template adds the tag of the repository and one link by that tag (dan-petty/devops-cli#9524, release 0.338.0).

## What Changes

- `k8s/event-stream/dashboard.toml` and `k8s/pixelfed/dashboard.toml` set `repo = "danielpetty.com"`.
- `k8s/event-stream/event-stream.json` and `k8s/pixelfed/pixelfed.json` are the regenerated output: the tags `danielpetty.com` and `slo` come first, and each file has the link `danielpetty.com dashboards`.
- Fits in one pull request.

## Capabilities

### New Capabilities

- `dashboard-repo`: both dashboards of the repository have the structure of their Grafana folder.

### Modified Capabilities

None.

## Impact

- Code: the two `dashboard.toml` files and the two generated JSON files (18 added lines each).
- The uid of each dashboard does not change, so alerts and links that name it stay valid.

## Feasibility

Confirmed on 2026-12-12 with `devops` at release 0.338.1: `devops grafana dashboards generate` changes only the tags and the links of the 2 JSON files, `generate --check` is clean after it, and `devops grafana dashboards lint k8s/event-stream k8s/pixelfed` reports 0 errors and 0 warnings for 40 panels.

## Existing Tool Considered

The generator and the field `repo` of devops-cli cover the need. The change builds no code.

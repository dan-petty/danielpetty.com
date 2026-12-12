# dashboard-repo Specification

## Purpose

Both dashboards of the repository have the structure of their Grafana folder, so a reader moves from one to the other.

## Requirements

### Requirement: Repo field in both dashboard specs

The `[[service]]` table of `k8s/event-stream/dashboard.toml` and of `k8s/pixelfed/dashboard.toml` SHALL each set `repo = "danielpetty.com"`.

#### Scenario: Lint accepts both specs

- **WHEN** an agent runs `devops grafana dashboards lint k8s/event-stream k8s/pixelfed` with the `devops` release that has dan-petty/devops-cli#9524
- **THEN** the command exits 0 and reports 0 warnings

### Requirement: Regenerated dashboard JSON is committed

The committed dashboard JSON of each spec SHALL be the output of `devops grafana dashboards generate` for that spec.

#### Scenario: No drift on either spec

- **WHEN** an agent runs `devops grafana dashboards generate --check` for each spec after the edit
- **THEN** the command exits 0 and reports no drift

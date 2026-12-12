# Design

## Decisions

- Set `repo` in the spec, not in the JSON. The generator owns the JSON, and `generate --check` fails when the JSON differs from its output.
- The value is `danielpetty.com`, the name of the repository and of the Grafana folder `dan-petty/danielpetty.com`.

## Rejected alternatives

- Add the link by hand to each JSON file. The next `generate --check` would fail, and a hand edit breaks the one style of the dashboards.

# Design: Vue/Hummingbird GitHub Pages workflow

## Decisions
- Publish on `push` to `main` (filtered to Markdown and workflow paths) and `workflow_dispatch` with least-privilege permissions.

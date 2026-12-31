# Tasks

## 1. Pin the dev container

Kind: configuration. Changes: `.devcontainer/devcontainer.json`, `.devcontainer/devcontainer-lock.json`.

- [x] 1.1 Name the Debian 13 image and the exact versions of the Features.
  - Verification: `$ devcontainer read-configuration --workspace-folder .`
- [x] 1.2 Write the lock file.
  - Verification: `$ devcontainer upgrade --workspace-folder . --dry-run`

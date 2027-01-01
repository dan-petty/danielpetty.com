# Tasks

## 1. Move the dev container

Kind: configuration. Changes: `.devcontainer/devcontainer.json`, `.devcontainer/devcontainer-lock.json`, `README.md`.

- [x] 1.1 Name the image and the Feature, and write the lock file.
  - Verification: `$ devcontainer read-configuration --workspace-folder .`
  - Verification: `$ devcontainer upgrade --workspace-folder . --dry-run`
- [x] 1.2 Name the dev container in `README.md`.
  - Verification: `$ grep -q 'podman-compose' README.md`

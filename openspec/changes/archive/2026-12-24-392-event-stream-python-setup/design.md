# Design

## Decisions

- **The tools are in a dependency group.** An extra is for the users of a package, and nobody installs this service as a package. uv installs the group `dev` by default, so a command with no flag is right.
- **The image build uses `--no-dev`.** Without it, the image holds nine more packages, among them `pytest` and `ruff`, and 42 MB more.
- **`httpx2` uses the CA certificates of the base image,** which is its default. The list of the image is the older one: `ca-certificates` 20250419+deb13u1 with 148 authorities, against 113 in `certifi` 2026.11.20. Both hold 103 of them. The image still trusts 45 that `certifi` held in 2024 or 2025 and removed since. It does not trust 10 that `certifi` added, of OISTE, SECOM, SwissSign, Telia, TrustAsia and e-Szigno. The deployment sets no feed, so the only TLS peer of the harvester is `api.github.com`. The list moves with the digest of the base image, which Renovate updates.
- **The lower bound of `httpx2` is the locked version,** as for each other package of this `pyproject.toml`. Renovate raises both together.

## Rejected alternatives

- **Keep the extra, and write `--extra dev` in the README.** A command that forgets the flag starts another version and shows no error.
- **Keep `httpx` 0.29.0 and `httpx-sse`.** Starlette 1.10.0 prints a deprecation for it, and its extra `full` asks for `httpx<0.29.0`. Two repositories would use two clients.
- **Give `httpx2` the list of `certifi`.** This keeps the newer list. It adds a direct dependency and code at both clients of the harvester, and devops-cli uses the default.

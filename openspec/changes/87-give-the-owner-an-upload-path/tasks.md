# Tasks

## 1. Record the owner's decision in the README upload bullet

Kind: other. Reads: `README.md`, `AGENTS.md`, `k8s/pixelfed/settings/.env`. Changes: `README.md`.

- [ ] 1.1 Rewrite the bullet `Upload path` of `README.md` so that it gives the final text and the reason in one place: `- **Upload path**: Cloudflare refuses a request above 100 MB, and each browser upload goes through Cloudflare. The server accepts 1 GiB a file (`MAX_PHOTO_SIZE=1048576`), so the edge sets the limit. A larger file has no upload path, by the owner's decision of 2026-11-26 (#87).` Keep the reference to #87 and the other bullets of the section Portfolio Settings as they are. Read `k8s/pixelfed/settings/.env` for the server limit and `AGENTS.md` for the rule that a leaf item which cannot be built as written gets no compensating code. Add no upload path, no listener, no second host name, no Cloudflare plan and no runtime code
  - Verification: `$ uv run devops ci docs` passes
- [ ] 1.2 Edit `README.md` to state the Cloudflare limit, the 1 GiB server limit and the owner's decision in the bullet Upload path
  - Verification: `$ uv run devops ci docs` passes

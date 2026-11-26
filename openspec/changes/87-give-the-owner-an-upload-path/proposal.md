# Proposal

## Why

The owner needs to upload a file above 100 MB to Pixelfed, for example a 4K timelapse video (#87). Cloudflare refuses a request above 100 MB, each browser upload goes through Cloudflare, and the server accepts 1 GiB a file. The owner decided on 2026-11-26 to leave the item open, so no upload path is built. The README states that a larger file has no upload path without giving the reason, so the change records the limits and the decision in the README and adds no path, listener, plan or code.

## What Changes

- Rewrite the bullet `Upload path` of `README.md` so that it states the Cloudflare limit of 100 MB, the 1 GiB limit of the server and the owner's decision of 2026-11-26 that a larger file has no upload path (#87).
- Add no upload path, no network listener, no second host name, no Cloudflare plan and no runtime code, because the owner decided on 2026-11-26 to leave the item open; AGENTS.md:10:`If a leaf item cannot be built as written, write no compensating code: comment the evidence on the issue and stop.`
- Change no manifest and no workflow, and keep the Service at k8s/pixelfed/service.yaml:9:`type: ClusterIP` with the one host k8s/pixelfed/ingress.yaml:14:`- host: pixelfed-danielpetty-com.example.com`, so the cluster keeps its one entry through the Cloudflare tunnel.
- Carry no spec delta, because the change alters no behavior that a consumer observes and changes only the document `README.md`; openspec/config.yaml:32:`A change that alters no behavior a consumer observes (tests, CI workflows, documentation, a refactor that`
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

- Documents: `README.md`

## Feasibility

- Probe line for the edited file: The path `README.md` is a file of the staging commit.
- Probe line for the rule that the change follows: The path `AGENTS.md` is a file of the staging commit.
- The probes gave no value for the constants: Not probed, the bound of 10 commands is reached: `It.browser`, `MB.upload`, `and.agent`, `curl`, `LoadBalancer`, `MAX_PHOTO_SIZE`, `POST_MAX_SIZE`; `read_file k8s/pixelfed/settings/.env 24-34` answered for them instead.
- `read_file k8s/pixelfed/settings/.env 24-34` showed k8s/pixelfed/settings/.env:29:`# One limit in KB for a photo and for a video: 1 GiB. POST_MAX_SIZE is the PHP limit of one request.`, k8s/pixelfed/settings/.env:30:`MAX_PHOTO_SIZE=1048576` and k8s/pixelfed/settings/.env:31:`POST_MAX_SIZE=1100M`, so the server takes 1 GiB a file and the edge sets the limit.
- Constant claim: `MAX_PHOTO_SIZE` is 1048576 at k8s/pixelfed/settings/.env:30:`MAX_PHOTO_SIZE=1048576`, one limit in KB, so the server limit is 1 GiB a file; the plan creates no constant and gives no new name to this bound.
- `read_file README.md 205-235` showed README.md:219:`- **Limits**: One file can have 1 GiB. One post can have 20 files. The account has no storage limit.`, README.md:221:`- **Upload path**: Cloudflare refuses a request above 100 MB, and each browser upload goes through Cloudflare.` and README.md:222:`A larger file has no upload path at this time (#87).`, the bullet that the change rewrites.
- `search_code Upload path` answered README.md:221 and README.md:222 only, and `search_code 100 MB` answered README.md:221 only, so one bullet is the only statement of the edge limit and the change touches one file.
- `read_file AGENTS.md 1-20` showed AGENTS.md:10:`If a leaf item cannot be built as written, write no compensating code: comment the evidence on the issue and stop.`, the rule that the plan follows by adding no path and no code.
- `read_file k8s/pixelfed/service.yaml 1-16` showed k8s/pixelfed/service.yaml:9:`type: ClusterIP`; `search_code kind: Service` answered 3 lines, and the only Service of `k8s/pixelfed` is k8s/pixelfed/service.yaml:2:`kind: Service`, so the web pods have no LAN entry and the plan adds none.
- `read_file k8s/pixelfed/ingress.yaml 1-61` showed two Ingress rules with one host, k8s/pixelfed/ingress.yaml:14:`- host: pixelfed-danielpetty-com.example.com`, so a second host name is a change to the manifests and the plan adds none.
- Comment 2 of the issue, of the owner with write access, decides the item: Owner decision, 2026-11-26: "leave >100 MB uploads issue unresolved". This item stays open, and no agent builds it. A decision of a person overrides the body text, so the plan adds no upload path and no upload procedure.
- `read_issue 90` showed the pull request merged and its body says it adds OAuth keys and a personal access client, and no upload procedure; `read_issue 85` showed the issue closed (completed) for the portfolio settings, so neither item delivers the upload path and neither blocks this change.
- `find_issues large upload pixelfed` answered #87 only, so no open item of the repository changes the upload path or the README bullet, and `dependencies` is empty because the context lists no overlap, no metric sender and no issue dependency.
- `read_spec pixelfed-settings` gave the purpose The settings of the hosted Pixelfed that this repository holds, and what each one gives to the admin and to a visitor of the host. and one requirement, `No warning of a failed update check`; no requirement states an upload path, so the change carries no spec delta.
- `read_file openspec/config.yaml 1-62` showed openspec/config.yaml:32:`A change that alters no behavior a consumer observes (tests, CI workflows, documentation, a refactor that`, the rule that sends a documentation change to `skip_specs` true.
- Not checked in this run: the 413 of a 101 MB POST and the pass of a 60 MB POST that the issue reports from 2026-11-26; the change sends no upload, so no live request repeats them.
- The item cannot be built as the acceptance asks, because the owner decided on 2026-11-26 to leave it open: the change builds no upload path, and the README states the limit and the reason.
- The plan names the security trigger path `k8s/`: it cites `k8s/pixelfed/service.yaml` and `k8s/pixelfed/ingress.yaml` as unchanged evidence, so `security` states what a person confirms and what fails when a listener appears.
- The first check against the real system is `uv run devops ci docs`, which exits non-zero when the edited README stops building; it needs no cluster, no client of a service and no network.
- The plan calls no function of the repository, so it names no precondition of a checkout, a client or a network for a call; its one program is the check `devops ci docs` of the runner image.
- Runner capability: `uv` and `devops` are tools of the runner image, and the verify needs no cluster token, no container engine and no network; `kustomize` is NOT_IN_RUNNER and the plan runs no manifest build, so no failure class of its own is needed.
- The body holds its one bullet under the heading `## Acceptance` and no heading `## Acceptance criteria`, so the plan gives no entry of `criteria` and claims no person-written criterion text.
- The change fits one pull request: one document, one group and no other file.

## Existing Tool Considered

`curl` with `kubectl port-forward` is the open, maintained pair that sends one file to the API of the Service `pixelfed-web` with no new network entry, and the issue records a local proof of a 259 MB video and a 90 MB photo through it. The change adopts no tool and builds no code, because the owner decided on 2026-11-26 to leave the item open.

## Dependencies

None.

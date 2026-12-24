# Say that the site is not public yet

## Why

`README.md` presents danielpetty.com and pixelfed.danielpetty.com as running sites (#372). The names have no address in public DNS, so the links fail and nobody can follow the account that the page names.

## What Changes

- The first screen of `README.md` says that the site is not public yet, and it links the steps of the local stack.
- The page tells no reader to follow an account that does not resolve.
- The section "Fediverse Discovery & Feeds" becomes "Planned Public Addresses".
- The change edits one document and no behavior, so it has no spec delta. It fits one pull request.

## Capabilities

None.

## Impact

`README.md` and the documentation site that shows it. The headings that alerts, manifests and specs name keep their text.

## Feasibility

- On 2026-12-24, public DNS gives no A or AAAA record for danielpetty.com, and NXDOMAIN for pixelfed.danielpetty.com.
- The section "Hosted Pixelfed on Kubernetes" says that Pixelfed runs on a temporary host with `ACTIVITY_PUB=false`, and that the move to the final domain will be a new installation.
- No other file of the repository names the section "Fediverse Discovery & Feeds".

## Existing Tool Considered

No tool is necessary. The change adds and deletes no code.

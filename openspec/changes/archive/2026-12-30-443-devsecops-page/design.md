# Design

## Decisions

- **One HTML file at `devsecops.html`.** Its links are relative, so it works on the project address and on the domain. A folder for each page gives an address with two levels, where a relative link of the 404 page fails.
- **The policy of the 404 page.** The page has no script and reads no feed.
- **The preview image of the front page.** It names the person, and it fits each page.
- **One page for DevSecOps and PCI.** The two are one service on the front page.

## Rejected alternatives

- A page for PCI alone: rejected, because the card of the front page has both and two short pages repeat each other.

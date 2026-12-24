# Design

## Decisions

- **The exact path and the method in the route.** The same pod serves the private site, with its API and its documentation pages. The tunnel also names the path, so two allow lists must fail before another path is public.
- **The policy test is an allow list.** It refuses each public route that is not the feed. A rule with no match serves each path, so it fails too.
- **A limit for all clients.** A limit for each client does not stop many addresses. One replica of the Gateway serves at most 200 requests at one time for all of its routes. At 10 requests a second, a burst of 20 and a time limit of 5 seconds, the feed holds at most 80 of them.
- **A body limit of 1 KiB.** The Gateway permits 4 MiB and keeps the body in memory. A GET of the feed has no body.
- **The host is a literal.** The other hosts are placeholders, because the private host must not be in a public repository. This host is public, and `FEED_URL` already names it.

## Rejected alternatives

- **An Ingress on the private plane.** Anonymous requests would enter the plane that also carries the private services.
- **CORS in the Gateway.** The event stream already sends the header for this route.
- **HTTP 403 for a request with a query.** The event stream ignores the query, and no edge cache holds the feed, so the rule has no effect today.

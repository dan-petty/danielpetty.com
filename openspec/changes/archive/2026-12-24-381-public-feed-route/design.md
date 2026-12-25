# Design

## Decisions

- **The exact path and the method in the route.** The same pod serves the private site, with its API and its documentation pages. The tunnel also names the path, so two allow lists refuse another path. Neither sees a path that changes after the match.
- **The policy test finds mistakes.** It reads plain manifests. It does not stop a person who hides an object on purpose, because the same change can also edit the test. The review of the pull request covers that, and the cluster permits only the one host.
- **The policy test is an allow list.** It compares the whole rule and not only the match. A URL rewrite sends the permitted address to another page of the pod, and the tunnel does not see that. A rule with no match serves each path, so it fails too. An AgentgatewayPolicy can also change the path, and it can select the route by a label or by the backend. So the render of `k8s/` has one such policy, which names only the route and sets only the limits.
- **A limit for all clients.** A limit for each client does not stop many addresses. One replica of the Gateway serves at most 200 requests at one time for all of its routes. At 10 requests a second, a burst of 20 and a time limit of 5 seconds, the feed holds at most 80 of them.
- **A body limit of 1 KiB.** The Gateway permits 4 MiB and keeps the body in memory. A GET of the feed has no body.
- **The host is a literal.** The other hosts are placeholders, because the private host must not be in a public repository. This host is public, and `FEED_URL` already names it.

## Rejected alternatives

- **An Ingress on the private plane.** Anonymous requests would enter the plane that also carries the private services.
- **CORS in the Gateway.** The event stream already sends the header for this route.
- **HTTP 403 for a request with a query.** The edge rules of the environment refuse such a request before the cache. The event stream ignores the query, so a second rule here adds nothing.

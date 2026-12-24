## ADDED Requirements

### Requirement: The feed is the only public route
The render of `k8s/` SHALL hold one route on the Gateway `public`. The route SHALL serve only the host `api.danielpetty.com` and SHALL have one rule: the method `GET` and the exact path `/feed.json`, to `event-stream:8000`, with no filter. Only the pods of the Gateway `public` and of the private ingress controller SHALL reach the HTTP port of the event stream.

#### Scenario: A wider route fails the check
- **WHEN** a public route has a path prefix, a second path, no method, another method, no match, no rule, a filter, another backend or another host, and `make k8s-policy` runs
- **THEN** the command fails and names the route

#### Scenario: Another path has no public answer
- **WHEN** a request for `/`, `/docs`, `/openapi.json`, `/readyz` or `/api/activities` reaches the Gateway with the host `api.danielpetty.com`
- **THEN** the Gateway answers 404, and the event stream gets no request

### Requirement: The public route has its own limits
An `AgentgatewayPolicy` SHALL limit the route on each proxy replica: 1 request a second with a burst of 29 for each client, 10 requests a second with a burst of 20 for all clients, a request body of 1 KiB and 5 seconds to the response headers. The policy SHALL name only the route and set nothing else. It SHALL be the only `AgentgatewayPolicy` of the render of `k8s/`, because such a policy can also change the path of a request.

#### Scenario: A policy that can change the request fails the check
- **WHEN** the policy of the public route sets a transformation, or the render has a second `AgentgatewayPolicy` with any target or namespace, and `make k8s-policy` runs
- **THEN** the command fails and names the route

#### Scenario: A route with no limits fails the check
- **WHEN** the render holds a public route that no `AgentgatewayPolicy` names, a policy of another namespace, or a policy that lacks one of the limits, and `make k8s-policy` runs
- **THEN** the command fails and names the route

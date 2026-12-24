# Proposal: route GET /feed.json on the public Gateway

## Why

`/feed.json` is made for anonymous readers (#377), and `FEED_URL` names `https://api.danielpetty.com/feed.json`. No route serves that address (#381), so the front page cannot show the recent work.

## What Changes

- `k8s/event-stream/route.yaml` adds the HTTPRoute `event-stream-feed` on the Gateway `public`: the host `api.danielpetty.com`, the exact path `/feed.json` and the method `GET`.
- The same file adds an AgentgatewayPolicy with the limits of that route: the rate for each client, the rate for all clients, the body size and the time.
- The NetworkPolicy `event-stream-ingress` admits the pods of the Gateway `public` to TCP 8000. The pod has the label `public-ingress-target`, which the egress policy of the Gateway selects.
- `policy/public_route.rego` fails when a public route of the render has another host or another rule, or when the namespace has another AgentgatewayPolicy than the one with the limits.
- The Ingresses of the private site do not change. #328 moves them.
- The change fits one pull request.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `public-feed`: adds the public route of the feed and its limits.

## Impact

- The environment must first permit the host for the namespace and the kind `AgentgatewayPolicy` for the service. Without them, Argo CD refuses the sync of the whole service.
- The new pod label restarts the event stream one time. The update strategy is `Recreate`, so the private site has no answer for some seconds.
- The address answers on the internet only after the environment adds the tunnel rule, the edge rules and the DNS record.

## Feasibility

- The premise holds. `kubectl get httproute -n danielpetty-com` returns no object, and `api.danielpetty.com` has no DNS record.
- The fields of the AgentgatewayPolicy are in the CRD of agentgateway v1.8.1, which the cluster runs. Other public and private routes of the cluster use the same fields.
- The egress policy of the Gateway in dan-petty/infra admits pods with `public-ingress-target: "true"` on TCP 8000.

## Existing Tool Considered

The Gateway API and agentgateway cover the route and its limits, and conftest runs the check. The change writes one Rego policy of about 65 lines for a rule that only this repository has: about 5,000 tokens to build, and one file with its test to keep. It deletes no internal code.

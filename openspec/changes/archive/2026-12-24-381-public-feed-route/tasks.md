# Tasks

## 1. Refuse a wider public route

Kind: behavior. Changes: `policy/public_route.rego`, `policy/public_route_test.rego`.

- [x] 1.1 Write failing tests: a second path, a second rule, a path prefix, no method, another method, no match, no rule, a changed path, another port, a second backend, another host, a second host, no limits, a missing limit, a policy that changes the request and a second policy with another target.
  - Verification: `$ conftest verify -p policy` fails without `policy/public_route.rego`
- [x] 1.2 Write the policy.
  - Verification: `$ make k8s-policy` exits 0

## 2. Add the route

Kind: manifests. Changes: `k8s/event-stream/route.yaml`, `k8s/event-stream/networkpolicy.yaml`, `k8s/event-stream/deployment.yaml`, `k8s/event-stream/kustomization.yaml`.

- [x] 2.1 Add the HTTPRoute, the AgentgatewayPolicy, the ingress rule and the pod label.
  - Verification: `$ make k8s-policy` exits 0, and `$ kustomize build k8s | yq 'select(.kind == "HTTPRoute") | .spec.rules[].matches[].path.value'` prints only `/feed.json`

## 3. Documents

Kind: documents. Changes: `README.md`, `services/event-stream/README.md`.

- [x] 3.1 Describe the public address and what the environment supplies.
  - Verification: `$ grep -c "api.danielpetty.com/feed.json" README.md` prints a number above 0

## Workflow follow-up

- An agent checks the route after the sync, through a port-forward to a pod of the Gateway with the header `Host: api.danielpetty.com`. The limit: `GET /feed.json` answers 200, and `/`, `/docs`, `/openapi.json`, `/readyz`, `/api/activities`, `/feed.json/`, `/feed%2ejson` and `POST /feed.json` answer 404. A GET with a body of 2 KiB answers 413. The private host answers as before. A second agent in a separate session compares the result with the acceptance criteria in one comment. After 1 failed retry the agent stops and comments the evidence.
- Pending a person: the merge of the pull request.

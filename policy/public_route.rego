# The public Gateway of the cluster serves only the feed of this repository (#381). The same
# pod also serves the private site, with its API and its documentation pages. So this policy is an
# allow list: a route of the render on that Gateway has one host and exactly one rule.
# - The rule is compared as a whole. A filter can change the path after the match, and another port
#   of the pod serves the metrics.
# - The render has one AgentgatewayPolicy. It names only the route, and it sets its
#   limits and nothing else. A policy can also change the path, and it can select a route by its label
#   or by its backend, so a second policy fails whatever its target is. Without the limits, one route
#   can use the capacity of the other public routes.
# The check finds mistakes in plain manifests. It does not stop a person who hides an object on purpose,
# because the same change can also edit this file. The review of the pull request covers that.
# `make k8s-policy` gives this policy the render of k8s/ as one input with `conftest test --combine`.
package public_route

host := "api.danielpetty.com"

feed_rule := {
	"matches": [{"method": "GET", "path": {"type": "Exact", "value": "/feed.json"}}],
	"backendRefs": [{"name": "event-stream", "port": 8000}],
}

limits := {"rateLimit", "buffer", "timeouts"}

objects contains entry.contents if {
	is_array(input)
	some entry in input
	is_object(entry.contents)
}

name(obj) := sprintf("%s/%s", [object.get(obj, ["metadata", "namespace"], ""), obj.metadata.name])

public_routes contains obj if {
	some obj in objects
	obj.kind in {"HTTPRoute", "GRPCRoute"}
	some parent in obj.spec.parentRefs
	parent.name == "public"
	parent.namespace == "ingress-public"
}

policies := [obj | some obj in objects; obj.kind == "AgentgatewayPolicy"]

# True only for the one permitted form. `not limited(route)` thus also refuses a policy that this rule
# cannot read, such as one with a null field.
limited(route) if {
	count(policies) == 1
	policies[0].metadata.namespace == route.metadata.namespace
	spec := policies[0].spec
	object.keys(spec) == {"targetRefs", "traffic"}
	spec.targetRefs == [{"group": "gateway.networking.k8s.io", "kind": route.kind, "name": route.metadata.name}]
	object.keys(spec.traffic) == limits
}

deny contains msg if {
	some route in public_routes
	object.get(route.spec, "hostnames", []) != [host]
	msg := sprintf("%s: a public route must serve only the host %s", [name(route), host])
}

deny contains msg if {
	some route in public_routes
	object.get(route.spec, "rules", []) != [feed_rule]
	msg := sprintf("%s: a public route must have only the rule GET /feed.json to event-stream:8000", [name(route)])
}

deny contains msg if {
	some route in public_routes
	not limited(route)
	msg := sprintf("%s: the render must have one AgentgatewayPolicy, which names only this public route and sets only its rate, body and time limits", [name(route)])
}

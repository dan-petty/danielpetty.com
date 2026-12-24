# The public Gateway of the cluster serves only the feed of this repository (#381). The same
# pod also serves the private site, with its API and its documentation pages. So this policy is an
# allow list: a route of the render on that Gateway has one host and exactly one rule.
# - The rule is compared as a whole. A filter can change the path after the match, and another port
#   of the pod serves the metrics.
# - An AgentgatewayPolicy that names the route sets its limits and nothing else, because it can also
#   change the path. Without these limits, one route can use the capacity of the other public routes.
# `make k8s-policy` gives this policy the render of k8s/ as one input with `conftest test --combine`.
package public_route

host := "api.danielpetty.com"

feed_rule := {
	"matches": [{"method": "GET", "path": {"type": "Exact", "value": "/feed.json"}}],
	"backendRefs": [{"name": "event-stream", "port": 8000}],
}

limits := {"traffic.rateLimit", "traffic.buffer", "traffic.timeouts"}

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

# The settings of each AgentgatewayPolicy that names the route.
settings(route) := {sprintf("%s.%s", [section, setting]) |
	some obj in objects
	obj.kind == "AgentgatewayPolicy"
	object.get(obj, ["metadata", "namespace"], "") == object.get(route, ["metadata", "namespace"], "")
	some target in obj.spec.targetRefs
	target.kind == route.kind
	target.name == route.metadata.name
	some section in ["traffic", "backend", "frontend"]
	some setting, _ in obj.spec[section]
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
	settings(route) != limits
	msg := sprintf("%s: an AgentgatewayPolicy must set the rate, body and time limits of this public route, and nothing else", [name(route)])
}

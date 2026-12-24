# The public Gateway of the cluster serves only the feed of this repository (#381). The same
# pod also serves the private site, with its API and its documentation pages. So this policy is an
# allow list: a route of the render on that Gateway serves one host, GET and one exact path.
# - A rule with no match serves each path, and a match with no method serves each method.
# - A route with no AgentgatewayPolicy has the limits of the Gateway only. Those let one route use
#   the capacity of the other public routes.
# `make k8s-policy` gives this policy the render of k8s/ as one input with `conftest test --combine`.
package public_route

host := "api.danielpetty.com"

allowed := {"method": "GET", "path": {"type": "Exact", "value": "/feed.json"}}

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

limited(route) if {
	some obj in objects
	obj.kind == "AgentgatewayPolicy"
	object.get(obj, ["metadata", "namespace"], "") == object.get(route, ["metadata", "namespace"], "")
	some target in obj.spec.targetRefs
	target.kind == route.kind
	target.name == route.metadata.name
}

deny contains msg if {
	some route in public_routes
	object.get(route.spec, "hostnames", []) != [host]
	msg := sprintf("%s: a public route must serve only the host %s", [name(route), host])
}

deny contains msg if {
	some route in public_routes
	some i, rule in route.spec.rules
	matches := object.get(rule, "matches", [])
	{match | some match in matches} != {allowed}
	msg := sprintf("%s: rule %d must match only GET with the exact path /feed.json", [name(route), i])
}

deny contains msg if {
	some route in public_routes
	not limited(route)
	msg := sprintf("%s: no AgentgatewayPolicy sets the limits of this public route", [name(route)])
}

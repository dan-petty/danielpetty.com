package public_route_test

import data.public_route

failures(objects) := {m | some m in public_route.deny with input as [{"path": "-", "contents": obj} | some obj in objects]}

feed := {"method": "GET", "path": {"type": "Exact", "value": "/feed.json"}}

route(hosts, rules) := {
	"apiVersion": "gateway.networking.k8s.io/v1",
	"kind": "HTTPRoute",
	"metadata": {"name": "feed", "namespace": "app"},
	"spec": {
		"parentRefs": [{"name": "public", "namespace": "ingress-public"}],
		"hostnames": hosts,
		"rules": rules,
	},
}

limits := {
	"apiVersion": "agentgateway.dev/v1alpha1",
	"kind": "AgentgatewayPolicy",
	"metadata": {"name": "feed", "namespace": "app"},
	"spec": {"targetRefs": [{"group": "gateway.networking.k8s.io", "kind": "HTTPRoute", "name": "feed"}]},
}

hosts := ["api.danielpetty.com"]

refused(rules) if count(failures([route(hosts, rules), limits])) == 1

test_the_feed_passes if count(failures([route(hosts, [{"matches": [feed]}]), limits])) == 0

test_a_second_path_fails if refused([{"matches": [feed, {"method": "GET", "path": {"type": "Exact", "value": "/docs"}}]}])

test_a_second_rule_fails if refused([{"matches": [feed]}, {"matches": [{"method": "GET", "path": {"type": "Exact", "value": "/docs"}}]}])

test_a_path_prefix_fails if refused([{"matches": [{"method": "GET", "path": {"type": "PathPrefix", "value": "/feed.json"}}]}])

test_a_match_with_no_method_fails if refused([{"matches": [{"path": {"type": "Exact", "value": "/feed.json"}}]}])

test_another_method_fails if refused([{"matches": [object.union(feed, {"method": "POST"})]}])

test_a_rule_with_no_match_fails if refused([{"backendRefs": [{"name": "event-stream", "port": 8000}]}])

test_another_host_fails if count(failures([route(["hooks.example.com"], [{"matches": [feed]}]), limits])) == 1

test_a_second_host_fails if count(failures([route(["api.danielpetty.com", "hooks.example.com"], [{"matches": [feed]}]), limits])) == 1

test_a_route_with_no_limits_fails if count(failures([route(hosts, [{"matches": [feed]}])])) == 1

test_limits_of_another_route_fail if {
	other := object.union(limits, {"spec": {"targetRefs": [{"kind": "HTTPRoute", "name": "other"}]}})
	count(failures([route(hosts, [{"matches": [feed]}]), other])) == 1
}

test_a_private_route_is_free if {
	private := object.union(route(["site.example.com"], [{}]), {"spec": {"parentRefs": [{"name": "private", "namespace": "ingress"}]}})
	count(failures([private])) == 0
}

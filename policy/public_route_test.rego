package public_route_test

import data.public_route

failures(objects) := {m | some m in public_route.deny with input as [{"path": "-", "contents": obj} | some obj in objects]}

feed := {"method": "GET", "path": {"type": "Exact", "value": "/feed.json"}}

docs := {"method": "GET", "path": {"type": "Exact", "value": "/docs"}}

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
	"spec": {
		"targetRefs": [{"group": "gateway.networking.k8s.io", "kind": "HTTPRoute", "name": "feed"}],
		"traffic": {
			"rateLimit": {"local": [{"requests": 1, "unit": "Seconds"}]},
			"buffer": {"request": {"maxBytes": "1Ki"}},
			"timeouts": {"request": "5s"},
		},
	},
}

backends := [{"name": "event-stream", "port": 8000}]

rule := {"matches": [feed], "backendRefs": backends}

rule_with(fields) := object.union(rule, fields)

hosts := ["api.danielpetty.com"]

refused(rules) if count(failures([route(hosts, rules), limits])) == 1

test_the_feed_passes if count(failures([route(hosts, [rule]), limits])) == 0

test_a_second_path_fails if refused([rule_with({"matches": [feed, docs]})])

test_a_second_rule_fails if refused([rule, rule_with({"matches": [docs]})])

test_a_path_prefix_fails if refused([rule_with({"matches": [{"method": "GET", "path": {"type": "PathPrefix", "value": "/feed.json"}}]})])

test_a_match_with_no_method_fails if refused([rule_with({"matches": [{"path": {"type": "Exact", "value": "/feed.json"}}]})])

test_another_method_fails if refused([rule_with({"matches": [object.union(feed, {"method": "POST"})]})])

test_a_rule_with_no_match_fails if refused([{"backendRefs": backends}])

test_a_route_with_no_rules_fails if {
	bare := route(hosts, [])
	count(failures([object.union(object.remove(bare, ["spec"]), {"spec": object.remove(bare.spec, ["rules"])}), limits])) == 1
}

test_a_changed_path_fails if {
	rewrite := {"type": "URLRewrite", "urlRewrite": {"path": {"type": "ReplaceFullPath", "replaceFullPath": "/docs"}}}
	refused([rule_with({"filters": [rewrite]})])
}

test_another_port_fails if refused([rule_with({"backendRefs": [{"name": "event-stream", "port": 9090}]})])

test_a_second_backend_fails if refused([rule_with({"backendRefs": array.concat(backends, [{"name": "other", "port": 8000}])})])

test_another_host_fails if count(failures([route(["hooks.example.com"], [rule]), limits])) == 1

test_a_second_host_fails if count(failures([route(["api.danielpetty.com", "hooks.example.com"], [rule]), limits])) == 1

test_a_route_with_no_limits_fails if count(failures([route(hosts, [rule])])) == 1

test_limits_of_another_route_fail if {
	other := object.union(limits, {"spec": {"targetRefs": [{"kind": "HTTPRoute", "name": "other"}]}})
	count(failures([route(hosts, [rule]), other])) == 1
}

test_a_policy_that_changes_the_request_fails if {
	changed := object.union(limits, {"spec": {"traffic": docs_path}})
	count(failures([route(hosts, [rule]), changed])) == 1
}

docs_path := {"transformation": {"request": {"set": [{"name": ":path", "value": "'/docs'"}]}}}

with_policy(spec) := failures([route(hosts, [rule]), limits, {
	"apiVersion": "agentgateway.dev/v1alpha1",
	"kind": "AgentgatewayPolicy",
	"metadata": {"name": "second", "namespace": "app"},
	"spec": spec,
}])

test_a_second_policy_with_a_selector_fails if {
	selector := {"group": "gateway.networking.k8s.io", "kind": "HTTPRoute", "matchLabels": {"app": "feed"}}
	count(with_policy({"targetSelectors": [selector], "traffic": docs_path})) == 1
}

test_a_second_policy_of_the_backend_fails if {
	service := {"group": "", "kind": "Service", "name": "event-stream"}
	count(with_policy({"targetRefs": [service], "backend": docs_path})) == 1
}

test_limits_with_a_selector_too_fail if {
	wider := object.union(limits, {"spec": {"targetSelectors": [{"kind": "HTTPRoute", "matchLabels": {"app": "feed"}}]}})
	count(failures([route(hosts, [rule]), wider])) == 1
}

# The rule must refuse a policy that it cannot read: a field is absent, null or of a wrong type.
test_a_second_policy_of_an_odd_form_fails if {
	service := {"targetRefs": [{"group": "", "kind": "Service", "name": "event-stream"}], "backend": docs_path}
	every spec in [object.union(service, {"traffic": null}), object.union(service, {"traffic": "x"}), {}, null] {
		count(with_policy(spec)) == 1
	}
}

test_limits_of_an_odd_form_fail if {
	every spec in [{}, null, {"targetRefs": limits.spec.targetRefs}, {"targetRefs": limits.spec.targetRefs, "traffic": null}] {
		odd := object.union(object.remove(limits, ["spec"]), {"spec": spec})
		count(failures([route(hosts, [rule]), odd])) == 1
	}
}

test_limits_in_another_namespace_fail if {
	moved := object.union(limits, {"metadata": {"namespace": "elsewhere"}})
	count(failures([route(hosts, [rule]), moved])) == 1
}

test_a_second_policy_with_no_namespace_fails if {
	other := object.union(object.remove(limits, ["metadata"]), {"metadata": {"name": "other"}})
	count(failures([route(hosts, [rule]), limits, other])) == 1
}

test_a_policy_with_no_rate_limit_fails if {
	partial := json.remove(limits, ["spec/traffic/rateLimit"])
	count(failures([route(hosts, [rule]), partial])) == 1
}

test_a_policy_with_no_time_limit_fails if {
	partial := json.remove(limits, ["spec/traffic/timeouts"])
	count(failures([route(hosts, [rule]), partial])) == 1
}

test_a_private_route_is_free if {
	private := object.union(route(["site.example.com"], [{}]), {"spec": {"parentRefs": [{"name": "private", "namespace": "ingress"}]}})
	count(failures([private])) == 0
}

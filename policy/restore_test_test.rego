package restore_test_test

import data.restore_test

# conftest test --combine gives the policy one input: a list with one entry {path, contents} for
# each object of the render.
render(objects) := [{"path": "-", "contents": obj} | some obj in objects]

failures(objects) := {m | some m in restore_test.deny with input as render(objects)}

has_message(objects, text) if {
	some m in failures(objects)
	contains(m, text)
}

schedule := {"apiVersion": "k8up.io/v1", "kind": "Schedule", "metadata": {"name": "app-storage", "namespace": "app"}}

store := {"apiVersion": "barmancloud.cnpg.io/v1", "kind": "ObjectStore", "metadata": {"name": "app-db-store", "namespace": "app"}}

cluster := {
	"apiVersion": "postgresql.cnpg.io/v1",
	"kind": "Cluster",
	"metadata": {"name": "app-db", "namespace": "app"},
	"spec": {"plugins": [{"name": "barman-cloud.cloudnative-pg.io", "parameters": {"barmanObjectName": "app-db-store"}}]},
}

cron_job(job_name) := {"apiVersion": "batch/v1", "kind": "CronJob", "metadata": {"name": job_name, "namespace": "app"}, "spec": {}}

template(plugin) := {
	"apiVersion": "v1",
	"kind": "ConfigMap",
	"metadata": {"name": "restore-database", "namespace": "app"},
	"data": {"cluster.json": json.marshal({
		"apiVersion": "postgresql.cnpg.io/v1",
		"kind": "Cluster",
		"metadata": {"name": "app-db-restore"},
		"spec": {"externalClusters": [{"name": "source", "plugin": plugin}]},
	})},
}

test_both_tests_present_passes if {
	failures([schedule, store, cluster, cron_job("k8up-restore-test"), cron_job("app-db-restore-test")]) == set()
}

test_a_render_with_no_source_passes if {
	failures([]) == set()
}

test_a_schedule_with_no_test_fails if {
	has_message([schedule], "K8up Schedule app/app-storage has no CronJob k8up-restore-test")
}

test_an_object_store_with_no_test_fails if {
	has_message([store, cluster], "ObjectStore app/app-db-store has no CronJob app-db-restore-test")
}

test_an_object_store_with_no_cluster_needs_its_own_name if {
	has_message([store], "has no CronJob app-db-store-restore-test")
}

test_a_suspended_test_fails if {
	suspended := object.union(cron_job("k8up-restore-test"), {"spec": {"suspend": true}})
	has_message([schedule, suspended], "CronJob app/k8up-restore-test is suspended")
}

test_a_scratch_template_without_a_wal_archiver_passes if {
	failures([template({"name": "barman-cloud.cloudnative-pg.io", "parameters": {"barmanObjectName": "app-db-store"}})]) == set()
}

test_a_scratch_template_with_a_wal_archiver_fails if {
	has_message([template({"name": "barman-cloud.cloudnative-pg.io", "isWALArchiver": true})], "scratch Cluster app-db-restore sets a plugin with isWALArchiver: true")
}

# The tenant AppProject refuses Role and RoleBinding, and the chart service-tenant forbids them in
# extraKinds (dan-petty/infra). The admin side grants the API access of a restore test.
test_a_role_fails if {
	has_message([{"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "Role", "metadata": {"name": "restore-test", "namespace": "app"}}], "Role app/restore-test")
}

test_a_role_binding_fails if {
	has_message([{"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "RoleBinding", "metadata": {"name": "restore-test", "namespace": "app"}}], "RoleBinding app/restore-test")
}

test_a_service_account_passes if {
	failures([{"apiVersion": "v1", "kind": "ServiceAccount", "metadata": {"name": "restore-test", "namespace": "app"}}]) == set()
}

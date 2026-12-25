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

schedule := {
	"apiVersion": "k8up.io/v1",
	"kind": "Schedule",
	"metadata": {"name": "app-storage", "namespace": "app"},
	"spec": {"prune": {"schedule": "0 5 * * *"}},
}

object_store(store_name, secret, path) := {
	"apiVersion": "barmancloud.cnpg.io/v1",
	"kind": "ObjectStore",
	"metadata": {"name": store_name, "namespace": "app"},
	"spec": {"configuration": {
		"destinationPath": path,
		"endpointURL": "http://s3.example.com",
		"s3Credentials": {
			"accessKeyId": {"name": secret, "key": "accessKey"},
			"secretAccessKey": {"name": secret, "key": "secretKey"},
		},
	}},
}

store := object_store("app-db-store", "object-store-backup", "s3://app/cnpg")

restore_store := object_store("app-db-store-restore", "object-store-restore", "s3://app/cnpg")

cluster := {
	"apiVersion": "postgresql.cnpg.io/v1",
	"kind": "Cluster",
	"metadata": {"name": "app-db", "namespace": "app"},
	"spec": {"plugins": [{"name": "barman-cloud.cloudnative-pg.io", "parameters": {"barmanObjectName": "app-db-store"}}]},
}

cron_job(job_name) := {"apiVersion": "batch/v1", "kind": "CronJob", "metadata": {"name": job_name, "namespace": "app"}, "spec": {}}

# The volume test: a late start of 7 h and a run of 1 h end before the next prune.
volume_test_with(secret, cron) := {
	"apiVersion": "batch/v1",
	"kind": "CronJob",
	"metadata": {"name": "k8up-restore-test", "namespace": "app"},
	"spec": {
		"schedule": cron,
		"timeZone": "Etc/UTC",
		"startingDeadlineSeconds": 25200,
		"jobTemplate": {"spec": {
			"activeDeadlineSeconds": 3600,
			"template": {"spec": {"containers": [{"name": "restore-test", "env": [{
				"name": "AWS_ACCESS_KEY_ID",
				"valueFrom": {"secretKeyRef": {"name": secret, "key": "accessKey"}},
			}]}]}},
		}},
	},
}

volume_test := volume_test_with("object-store-restore", "30 20 1 * *")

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

# The database test: the scratch Cluster reads the backup through a store of its own.
scratch(store_name) := template({"name": "barman-cloud.cloudnative-pg.io", "parameters": {"barmanObjectName": store_name}})

database_test := [store, cluster, cron_job("app-db-restore-test"), restore_store, scratch("app-db-store-restore")]

test_both_tests_present_passes if {
	failures([schedule, store, cluster, volume_test, cron_job("app-db-restore-test")]) == set()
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
	failures(database_test) == set()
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

test_a_restore_store_needs_no_test_of_its_own if {
	not has_message(database_test, "app-db-store-restore-restore-test")
}

test_a_volume_test_with_the_backup_key_fails if {
	has_message([schedule, volume_test_with("object-store-backup", "30 20 1 * *")], "CronJob app/k8up-restore-test reads Secret object-store-backup")
}

test_a_volume_test_with_no_restore_key_fails if {
	has_message([schedule, volume_test_with("other", "30 20 1 * *")], "CronJob app/k8up-restore-test does not read Secret object-store-restore")
}

test_a_database_test_with_the_backup_key_fails if {
	job := json.patch(volume_test_with("object-store-backup", "30 7 9 * *"), [{"op": "replace", "path": "/metadata/name", "value": "app-db-restore-test"}])
	has_message([job], "CronJob app/app-db-restore-test reads Secret object-store-backup")
}

test_a_scratch_template_that_reads_the_store_of_its_source_fails if {
	has_message([store, cluster, cron_job("app-db-restore-test"), scratch("app-db-store")], "ObjectStore app/app-db-store with a Secret that is not object-store-restore")
}

test_a_scratch_template_with_the_backup_key_fails if {
	inline := template({"name": "barman-cloud.cloudnative-pg.io", "parameters": {"key": "object-store-backup"}})
	has_message([inline], "scratch Cluster app-db-restore reads Secret object-store-backup")
}

test_a_scratch_template_with_no_store_in_the_render_fails if {
	has_message([store, cluster, cron_job("app-db-restore-test"), scratch("app-db-store-restore")], "ObjectStore app/app-db-store-restore, which the render does not hold")
}

test_a_restore_store_of_another_path_fails if {
	other := object_store("app-db-store-restore", "object-store-restore", "s3://app/old")
	has_message([store, cluster, cron_job("app-db-restore-test"), other, scratch("app-db-store-restore")], "ObjectStore app/app-db-store-restore reads s3://app/old")
}

test_a_volume_test_soon_after_the_prune_fails if {
	has_message([schedule, volume_test_with("object-store-restore", "30 6 1 * *")], "CronJob app/k8up-restore-test can run at the time of the prune")
}

test_a_volume_test_that_can_reach_the_next_prune_fails if {
	late := json.patch(volume_test, [{"op": "replace", "path": "/spec/startingDeadlineSeconds", "value": 86400}])
	has_message([schedule, late], "CronJob app/k8up-restore-test can run at the time of the prune")
}

test_a_volume_test_with_no_fixed_time_fails if {
	has_message([schedule, volume_test_with("object-store-restore", "@monthly")], "CronJob app/k8up-restore-test can run at the time of the prune")
}

test_a_volume_test_in_another_time_zone_fails if {
	every patch in [
		{"op": "replace", "path": "/spec/timeZone", "value": "America/New_York"},
		{"op": "remove", "path": "/spec/timeZone"},
	] {
		has_message([schedule, json.patch(volume_test, [patch])], "CronJob app/k8up-restore-test can run at the time of the prune")
	}
}

test_a_volume_test_with_no_start_deadline_fails if {
	open := json.patch(volume_test, [{"op": "remove", "path": "/spec/startingDeadlineSeconds"}])
	has_message([schedule, open], "CronJob app/k8up-restore-test can run at the time of the prune")
}

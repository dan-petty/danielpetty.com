package backup_test

import data.backup

failures(obj) := {m | some m in backup.deny with input as obj}

has_message(obj, text) if {
	some m in failures(obj)
	contains(m, text)
}

resource(kind, name) := {
	"apiVersion": "k8up.io/v1",
	"kind": kind,
	"metadata": {"name": name, "namespace": "app"},
}

wait := {
	"name": "wait-for-object-store",
	"image": "docker.io/library/busybox:1.38",
	"command": ["sh", "-c", "until nc -z -w 3 store.example.com 8333; do sleep 1; done"],
}

pod_config(pod_spec) := object.union(resource("PodConfig", "workload-backup"), {"spec": {"template": {"spec": pod_spec}}})

backend := {"s3": {"endpoint": "http://store.example.com:8333", "bucket": "backups-app"}}

schedule(spec) := object.union(resource("Schedule", "workload-backup"), {"spec": object.union({"backend": backend}, spec)})

ref := {"name": "workload-backup"}

test_a_pod_config_with_an_init_container_passes if {
	failures(pod_config({"initContainers": [wait], "containers": [{"name": "k8up"}]})) == set()
}

test_a_pod_config_with_no_init_container_fails if {
	has_message(pod_config({"containers": [{"name": "k8up"}]}), "PodConfig app/workload-backup sets no init container")
}

test_a_pod_config_with_an_empty_init_container_list_fails if {
	has_message(pod_config({"initContainers": [], "containers": [{"name": "k8up"}]}), "PodConfig app/workload-backup sets no init container")
}

test_a_pod_config_with_a_null_init_container_list_fails if {
	has_message(pod_config({"initContainers": null}), "PodConfig app/workload-backup sets no init container")
}

test_a_pod_config_with_no_template_fails if {
	has_message(resource("PodConfig", "workload-backup"), "PodConfig app/workload-backup sets no init container")
}

test_a_pod_config_of_another_group_is_not_read if {
	other := {"apiVersion": "example.com/v1", "kind": "PodConfig", "metadata": {"name": "other"}, "spec": {}}
	failures(other) == set()
}

test_an_object_with_no_api_version_is_not_read if {
	failures({"kind": "ConfigMap", "metadata": {"name": "other"}}) == set()
}

test_a_schedule_with_a_pod_config_passes if {
	failures(schedule({"podConfigRef": ref, "backup": {"schedule": "0 3 * * *"}, "prune": {"schedule": "0 5 * * 0"}})) == set()
}

test_each_job_of_a_schedule_with_no_pod_config_fails if {
	obj := schedule({"backup": {"schedule": "0 3 * * *"}, "prune": {"schedule": "0 5 * * 0"}})
	has_message(obj, "the backup of Schedule app/workload-backup reads no PodConfig")
	has_message(obj, "the prune of Schedule app/workload-backup reads no PodConfig")
}

test_a_schedule_job_with_its_own_pod_config_passes if {
	failures(schedule({"check": {"schedule": "0 6 * * 0", "podConfigRef": ref}})) == set()
}

test_a_schedule_job_with_an_empty_pod_config_name_fails if {
	obj := schedule({"podConfigRef": {"name": ""}, "check": {"schedule": "0 6 * * 0", "podConfigRef": {"name": ""}}})
	has_message(obj, "the check of Schedule app/workload-backup reads no PodConfig")
}

test_a_one_off_backup_with_no_pod_config_fails if {
	has_message(object.union(resource("Backup", "manual"), {"spec": {"backend": backend}}), "Backup app/manual reads no PodConfig")
}

test_a_one_off_restore_with_a_pod_config_passes if {
	failures(object.union(resource("Restore", "manual"), {"spec": {"backend": backend, "podConfigRef": ref}})) == set()
}

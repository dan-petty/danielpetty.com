package backup_test

import data.backup

# conftest test --combine gives the policy one input: a list with one entry {path, contents} for
# each object of the render. kustomize build writes the render to stdin, so the path is "-".
render(objects) := [{"path": "-", "contents": obj} | some obj in objects]

failures(objects) := {m | some m in backup.deny with input as render(objects)}

has_message(objects, text) if {
	some m in failures(objects)
	contains(m, text)
}

resource(kind, name, namespace) := {
	"apiVersion": "k8up.io/v1",
	"kind": kind,
	"metadata": {"name": name, "namespace": namespace},
}

wait := {
	"name": "wait-for-object-store",
	"image": "docker.io/library/busybox:1.38",
	"command": ["sh", "-c", "until nc -z -w 3 store.example.com 8333; do sleep 1; done"],
}

pod_config(pod_spec) := object.union(resource("PodConfig", "workload-backup", "app"), {"spec": {"template": {"spec": pod_spec}}})

waiting_pod_config := pod_config({"initContainers": [wait], "containers": [{"name": "k8up"}]})

backend := {"s3": {"endpoint": "http://store.example.com:8333", "bucket": "backups-app"}}

schedule(spec) := object.union(resource("Schedule", "workload-backup", "app"), {"spec": object.union({"backend": backend}, spec)})

one_off(kind, spec) := object.union(resource(kind, "manual", "app"), {"spec": object.union({"backend": backend}, spec)})

ref := {"name": "workload-backup"}

missing_ref := {"name": "workload-backupp"}

test_a_pod_config_that_waits_passes if {
	failures([waiting_pod_config]) == set()
}

test_a_render_with_no_k8up_object_passes if {
	failures([]) == set()
}

test_a_pod_config_with_no_init_container_fails if {
	has_message([pod_config({"containers": [{"name": "k8up"}]})], "PodConfig app/workload-backup sets no init container wait-for-object-store")
}

test_a_pod_config_with_an_empty_init_container_list_fails if {
	has_message([pod_config({"initContainers": [], "containers": [{"name": "k8up"}]})], "PodConfig app/workload-backup sets no init container wait-for-object-store")
}

test_a_pod_config_with_a_null_init_container_list_fails if {
	has_message([pod_config({"initContainers": null})], "PodConfig app/workload-backup sets no init container wait-for-object-store")
}

test_a_pod_config_with_no_template_fails if {
	has_message([resource("PodConfig", "workload-backup", "app")], "PodConfig app/workload-backup sets no init container wait-for-object-store")
}

test_a_pod_config_with_only_another_init_container_fails if {
	other := {"name": "init-env", "image": "docker.io/library/busybox:1.38", "command": ["true"]}
	has_message([pod_config({"initContainers": [other], "containers": [{"name": "k8up"}]})], "PodConfig app/workload-backup sets no init container wait-for-object-store")
}

test_a_pod_config_of_another_group_is_not_read if {
	other := {"apiVersion": "example.com/v1", "kind": "PodConfig", "metadata": {"name": "other"}, "spec": {}}
	failures([other]) == set()
}

test_an_object_with_no_api_version_is_not_read if {
	failures([{"kind": "ConfigMap", "metadata": {"name": "other"}}]) == set()
}

test_an_empty_document_is_not_read if {
	failures([null, waiting_pod_config]) == set()
}

test_an_input_that_is_not_combined_fails if {
	some m in backup.deny with input as waiting_pod_config
	contains(m, "conftest test --combine")
}

test_a_schedule_with_a_pod_config_passes if {
	failures([waiting_pod_config, schedule({"podConfigRef": ref, "backup": {"schedule": "0 3 * * *"}, "prune": {"schedule": "0 5 * * 0"}})]) == set()
}

test_each_job_of_a_schedule_with_no_pod_config_fails if {
	objects := [waiting_pod_config, schedule({"backup": {"schedule": "0 3 * * *"}, "prune": {"schedule": "0 5 * * 0"}})]
	has_message(objects, "the backup of Schedule app/workload-backup reads no PodConfig")
	has_message(objects, "the prune of Schedule app/workload-backup reads no PodConfig")
}

test_a_schedule_job_with_its_own_pod_config_passes if {
	failures([waiting_pod_config, schedule({"check": {"schedule": "0 6 * * 0", "podConfigRef": ref}})]) == set()
}

test_a_schedule_job_with_a_null_ref_reads_the_ref_of_the_schedule if {
	failures([waiting_pod_config, schedule({"podConfigRef": ref, "check": {"schedule": "0 6 * * 0", "podConfigRef": null}})]) == set()
}

test_a_schedule_job_with_an_empty_ref_name_under_a_valid_schedule_ref_fails if {
	objects := [waiting_pod_config, schedule({"podConfigRef": ref, "backup": {"schedule": "0 3 * * *", "podConfigRef": {"name": ""}}})]
	has_message(objects, "the backup of Schedule app/workload-backup reads no PodConfig")
}

test_a_schedule_ref_to_a_missing_pod_config_fails if {
	objects := [waiting_pod_config, schedule({"podConfigRef": missing_ref, "backup": {"schedule": "0 3 * * *"}})]
	has_message(objects, "the backup of Schedule app/workload-backup names PodConfig app/workload-backupp, which the render does not hold")
}

test_a_schedule_job_ref_to_a_missing_pod_config_fails if {
	objects := [waiting_pod_config, schedule({"podConfigRef": ref, "prune": {"schedule": "0 5 * * 0", "podConfigRef": missing_ref}})]
	has_message(objects, "the prune of Schedule app/workload-backup names PodConfig app/workload-backupp, which the render does not hold")
}

test_a_schedule_ref_to_a_pod_config_of_another_namespace_fails if {
	other := object.union(waiting_pod_config, {"metadata": {"namespace": "other"}})
	objects := [other, schedule({"podConfigRef": ref, "backup": {"schedule": "0 3 * * *"}})]
	has_message(objects, "the backup of Schedule app/workload-backup names PodConfig app/workload-backup, which the render does not hold")
}

test_a_one_off_backup_with_no_pod_config_fails if {
	has_message([waiting_pod_config, one_off("Backup", {})], "Backup app/manual reads no PodConfig")
}

test_a_one_off_backup_with_a_ref_to_a_missing_pod_config_fails if {
	has_message([waiting_pod_config, one_off("Backup", {"podConfigRef": missing_ref})], "Backup app/manual names PodConfig app/workload-backupp, which the render does not hold")
}

test_a_one_off_restore_with_a_pod_config_passes if {
	failures([waiting_pod_config, one_off("Restore", {"podConfigRef": ref})]) == set()
}

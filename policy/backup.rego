# Each K8up pod waits for the object store before restic dials it (#252). restic dials the S3 port
# of the object store one time at the start of each backup, check and prune pod, and stops on the
# first refusal. kube-router admits a new pod as a source of the S3 rule of the object store only at
# its next policy sync, so a pod with no wait fails its first start. The cause is outside this
# repository, so this policy fails when a K8up pod can start with no wait:
# - a PodConfig that sets no init container;
# - a job of a Schedule, or a one-off job, that reads no PodConfig. A job of a Schedule reads its
#   own podConfigRef, else the one of the Schedule (operator/schedulecontroller/handler.go of K8up
#   v2.16.1).
# `make k8s-policy` gives this policy each object of the render of k8s/ as one input.
package backup

group := "k8up.io"

# The jobs of a Schedule, and the kinds of K8up that start a pod against a restic repository.
schedule_jobs := {"archive", "backup", "check", "prune", "restore"}

job_kinds := {"Archive", "Backup", "Check", "Prune", "Restore"}

k8up if {
	api_version := object.get(input, "apiVersion", "")
	is_string(api_version)
	startswith(api_version, sprintf("%s/", [group]))
}

name := sprintf("%s/%s", [object.get(input, ["metadata", "namespace"], ""), object.get(input, ["metadata", "name"], "")])

init_containers := containers if {
	containers := object.get(input, ["spec", "template", "spec", "initContainers"], [])
	is_array(containers)
} else := []

pod_config_name(spec) := ref_name if {
	ref_name := spec.podConfigRef.name
	is_string(ref_name)
	ref_name != ""
}

deny contains msg if {
	k8up
	input.kind == "PodConfig"
	count(init_containers) == 0
	msg := sprintf("PodConfig %s sets no init container, so its K8up pods dial the object store before the network policy admits them", [name])
}

deny contains msg if {
	k8up
	input.kind == "Schedule"
	some job in schedule_jobs
	is_object(input.spec[job])
	not pod_config_name(input.spec[job])
	not pod_config_name(input.spec)
	msg := sprintf("the %s of Schedule %s reads no PodConfig, so its pods get no init container that waits for the object store", [job, name])
}

deny contains msg if {
	k8up
	input.kind in job_kinds
	not pod_config_name(object.get(input, "spec", {}))
	msg := sprintf("%s %s reads no PodConfig, so its pod gets no init container that waits for the object store", [input.kind, name])
}

# Each K8up pod waits for the object store before restic dials it (#252). restic dials the S3 port
# of the object store one time at the start of each backup, check and prune pod, and stops on the
# first refusal. kube-router admits a new pod as a source of the S3 rule of the object store only at
# its next policy sync, so a pod with no wait fails its first start. The cause is outside this
# repository, so this policy fails when a K8up pod can start with no wait:
# - a PodConfig that sets no init container `wait-for-object-store`;
# - a job of a Schedule, or a one-off job, that reads no PodConfig or names a PodConfig that the
#   render does not hold in its namespace. A job of a Schedule reads its own podConfigRef when it is
#   set, else the one of the Schedule (operator/schedulecontroller/handler.go of K8up v2.16.1). When
#   K8up cannot find the PodConfig, NewPodConfig (api/v1/podconfig_types.go) returns no object and no
#   error, and the pod starts with no PodConfig (operator/job/job.go).
# `make k8s-policy` gives this policy the render of k8s/ as one input with `conftest test --combine`:
# a list with one entry {path, contents} for each object.
package backup

group := "k8up.io"

wait_container := "wait-for-object-store"

# The jobs of a Schedule, and the kinds of K8up that start a pod against a restic repository.
schedule_jobs := {"archive", "backup", "check", "prune", "restore"}

job_kinds := {"Archive", "Backup", "Check", "Prune", "Restore"}

k8up_objects contains obj if {
	is_array(input)
	some entry in input
	obj := object.get(entry, "contents", null)
	is_object(obj)
	api_version := object.get(obj, "apiVersion", "")
	is_string(api_version)
	startswith(api_version, sprintf("%s/", [group]))
}

namespace(obj) := object.get(obj, ["metadata", "namespace"], "")

name(obj) := sprintf("%s/%s", [namespace(obj), object.get(obj, ["metadata", "name"], "")])

# The namespace/name of each PodConfig of the render.
pod_configs := {name(obj) |
	some obj in k8up_objects
	obj.kind == "PodConfig"
}

init_containers(obj) := containers if {
	containers := object.get(obj, ["spec", "template", "spec", "initContainers"], [])
	is_array(containers)
} else := []

waits(obj) if {
	some container in init_containers(obj)
	container.name == wait_container
}

# The podConfigRef that K8up reads for a job of a Schedule.
job_ref(schedule_spec, job_spec) := job_spec.podConfigRef if {
	job_spec.podConfigRef != null
} else := object.get(schedule_spec, "podConfigRef", null)

ref_name(ref) := ref.name if {
	is_string(ref.name)
	ref.name != ""
}

# Why the reference `ref` of the K8up object `obj` gives its pods no PodConfig. Undefined when the
# reference names a PodConfig of the render in the namespace of `obj`.
ref_problem(obj, ref) := "reads no PodConfig" if {
	not ref_name(ref)
} else := sprintf("names PodConfig %s, which the render does not hold", [key]) if {
	key := sprintf("%s/%s", [namespace(obj), ref_name(ref)])
	not key in pod_configs
}

# Without --combine, conftest gives each object as its own input, so this policy cannot see the
# PodConfig that a Schedule names.
deny contains msg if {
	not is_array(input)
	msg := "policy backup reads the render as one input: run conftest test --combine"
}

deny contains msg if {
	some obj in k8up_objects
	obj.kind == "PodConfig"
	not waits(obj)
	msg := sprintf("PodConfig %s sets no init container %s, so its K8up pods dial the object store before the network policy admits them", [name(obj), wait_container])
}

deny contains msg if {
	some obj in k8up_objects
	obj.kind == "Schedule"
	spec := object.get(obj, "spec", {})
	some job in schedule_jobs
	is_object(spec[job])
	problem := ref_problem(obj, job_ref(spec, spec[job]))
	msg := sprintf("the %s of Schedule %s %s, so its pods get no init container that waits for the object store", [job, name(obj), problem])
}

deny contains msg if {
	some obj in k8up_objects
	obj.kind in job_kinds
	problem := ref_problem(obj, object.get(obj, ["spec", "podConfigRef"], null))
	msg := sprintf("%s %s %s, so its pod gets no init container that waits for the object store", [obj.kind, name(obj), problem])
}

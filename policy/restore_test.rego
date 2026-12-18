# Each backup has a monthly restore test (#224, k8s/backup/restore-test/). A backup that no test
# restored is not known to restore, and the alert BackupRestoreTestStale of dan-petty/homelab selects
# the tests by the ending `-restore-test`. So this policy fails when the render holds a source with
# no test, and it holds the limit that a scratch Cluster archives no WAL:
# - a K8up Schedule needs a CronJob `k8up-restore-test` in its namespace;
# - an ObjectStore of the Barman Cloud plugin needs a CronJob `<cluster>-restore-test` in its
#   namespace for each Cluster that names it in a plugin (`barmanObjectName`), or
#   `<objectstore>-restore-test` when no Cluster of the render names it;
# - a test CronJob is not suspended;
# - a ConfigMap value that holds a CloudNativePG Cluster (the scratch Cluster template of a database
#   test) sets no plugin with `isWALArchiver: true`, in `plugins` or in an external Cluster, so the
#   scratch Cluster writes no WAL to the ObjectStore of its source;
# - the render holds no Role or RoleBinding: the AppProject of the tenant refuses them, so Argo CD
#   cannot sync the render. The admin side grants the API access of a test (dan-petty/homelab).
# `make k8s-policy` gives this policy the render of k8s/ as one input with `conftest test --combine`:
# a list with one entry {path, contents} for each object.
package restore_test

plugin := "barman-cloud.cloudnative-pg.io"

objects contains obj if {
	is_array(input)
	some entry in input
	obj := object.get(entry, "contents", null)
	is_object(obj)
}

group(obj) := split(object.get(obj, "apiVersion", ""), "/")[0] if contains(object.get(obj, "apiVersion", ""), "/")

else := ""

namespace(obj) := object.get(obj, ["metadata", "namespace"], "")

name(obj) := sprintf("%s/%s", [namespace(obj), object.get(obj, ["metadata", "name"], "")])

of_kind(g, kind) := {obj |
	some obj in objects
	group(obj) == g
	obj.kind == kind
}

cron_jobs := {name(obj): obj | some obj in of_kind("batch", "CronJob")}

# The Barman Cloud plugin parameters of a Cluster.
store_names(cluster_obj) := {object.get(p.parameters, "barmanObjectName", "") |
	some p in object.get(object.get(cluster_obj, "spec", {}), "plugins", [])
	p.name == plugin
}

# The CronJob names that an ObjectStore needs.
required_for_store(store) := {sprintf("%s-restore-test", [c.metadata.name]) |
	some c in of_kind("postgresql.cnpg.io", "Cluster")
	namespace(c) == namespace(store)
	store.metadata.name in store_names(c)
}

needed(store) := required_for_store(store) if count(required_for_store(store)) > 0

else := {sprintf("%s-restore-test", [store.metadata.name])}

needs contains {"source": obj, "kind": "K8up Schedule", "cron_job": "k8up-restore-test"} if {
	some obj in of_kind("k8up.io", "Schedule")
}

needs contains {"source": obj, "kind": "ObjectStore", "cron_job": cron_job_name} if {
	some obj in of_kind("barmancloud.cnpg.io", "ObjectStore")
	some cron_job_name in needed(obj)
}

deny contains msg if {
	some need in needs
	key := sprintf("%s/%s", [namespace(need.source), need.cron_job])
	not cron_jobs[key]
	msg := sprintf("%s %s has no CronJob %s in its namespace, so no monthly restore test proves its backup", [need.kind, name(need.source), need.cron_job])
}

deny contains msg if {
	some kind in {"Role", "RoleBinding"}
	some obj in of_kind("rbac.authorization.k8s.io", kind)
	msg := sprintf("%s %s is not allowed: the AppProject of the tenant refuses it, so the admin side grants this access", [kind, name(obj)])
}

deny contains msg if {
	some need in needs
	key := sprintf("%s/%s", [namespace(need.source), need.cron_job])
	cron_jobs[key].spec.suspend == true
	msg := sprintf("CronJob %s is suspended, so the restore test of %s %s never runs", [key, need.kind, name(need.source)])
}

# The Cluster objects that the values of a ConfigMap hold.
templates contains doc if {
	some obj in of_kind("", "ConfigMap")
	some value in object.get(obj, "data", {})
	contains(value, "postgresql.cnpg.io")
	doc := yaml.unmarshal(value)
	is_object(doc)
	doc.kind == "Cluster"
}

# The plugins of a Cluster that can archive WAL: its `plugins`, and the `plugin` of each external
# Cluster, which has the same field.
archiver_candidates(cluster_obj) := array.concat(
	object.get(object.get(cluster_obj, "spec", {}), "plugins", []),
	[ext.plugin |
		some ext in object.get(object.get(cluster_obj, "spec", {}), "externalClusters", [])
		is_object(ext.plugin)
	],
)

deny contains msg if {
	some t in templates
	some p in archiver_candidates(t)
	p.isWALArchiver == true
	msg := sprintf("scratch Cluster %s sets a plugin with isWALArchiver: true, so a restore test would archive WAL to the ObjectStore of its source", [t.metadata.name])
}

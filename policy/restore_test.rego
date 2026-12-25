# Each backup has a monthly restore test (#224, k8s/backup/restore-test/). A backup that no test
# restored is not known to restore, and the alert BackupRestoreTestStale of dan-petty/homelab selects
# the tests by the ending `-restore-test`. So this policy fails when the render holds a source with
# no test, and it holds the limit that a scratch Cluster archives no WAL:
# - a K8up Schedule needs a CronJob `k8up-restore-test` in its namespace;
# - an ObjectStore of the Barman Cloud plugin needs a CronJob `<cluster>-restore-test` in its
#   namespace for each Cluster that names it in a plugin (`barmanObjectName`), or
#   `<objectstore>-restore-test` when no Cluster of the render names it. An ObjectStore that only a
#   scratch Cluster reads is no source, so it needs no test;
# - a test CronJob is not suspended;
# - a test reads the object store with the read-only key of Secret `object-store-restore` and never
#   with the key of the backups, Secret `object-store-backup`, which can delete each backup (#368):
#   the CronJob of a volume test names the read-only Secret, and the scratch Cluster of a database
#   test recovers from an ObjectStore of the render that names only that Secret. This ObjectStore has
#   the path of an ObjectStore that a Cluster writes, so the test reads the live backup;
# - a volume test reads the repository with no lock, because its key can write none, so it stays out
#   of the time of the prune: it has the time zone of the prune, UTC, it starts 14 h or more after the
#   start of the prune, and the latest start (`startingDeadlineSeconds`) and the longest run
#   (`activeDeadlineSeconds`) end before the next prune;
# - a ConfigMap value that holds a CloudNativePG Cluster (the scratch Cluster template of a database
#   test) sets no plugin with `isWALArchiver: true`, in `plugins` or in an external Cluster, so the
#   scratch Cluster writes no WAL to the ObjectStore of its source;
# - the render holds no Role or RoleBinding: the AppProject of the tenant refuses them, so Argo CD
#   cannot sync the render. The admin side grants the API access of a test (dan-petty/homelab).
# `make k8s-policy` gives this policy the render of k8s/ as one input with `conftest test --combine`:
# a list with one entry {path, contents} for each object.
package restore_test

plugin := "barman-cloud.cloudnative-pg.io"

backup_secret := "object-store-backup"

restore_secret := "object-store-restore"

minutes_after_prune := 840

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

else := set() if name(store) in {r.store | some r in recoveries}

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

# The Cluster objects that the values of a ConfigMap hold, with the namespace of the ConfigMap.
templates contains {"namespace": namespace(obj), "cluster": doc} if {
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
	some p in archiver_candidates(t.cluster)
	p.isWALArchiver == true
	msg := sprintf("scratch Cluster %s sets a plugin with isWALArchiver: true, so a restore test would archive WAL to the ObjectStore of its source", [t.cluster.metadata.name])
}

stores := {name(obj): obj | some obj in of_kind("barmancloud.cnpg.io", "ObjectStore")}

# The ObjectStore that each scratch Cluster recovers from.
recoveries contains {"cluster": t.cluster.metadata.name, "namespace": t.namespace, "store": store} if {
	some t in templates
	some ext in t.cluster.spec.externalClusters
	ext.plugin.name == plugin
	store := sprintf("%s/%s", [t.namespace, ext.plugin.parameters.barmanObjectName])
}

store_secrets(store) := {credential.name | some credential in store.spec.configuration.s3Credentials}

store_path(store) := [store.spec.configuration.endpointURL, store.spec.configuration.destinationPath]

# The paths of the ObjectStores that a Cluster writes.
written_paths(ns) := {store_path(store) |
	some store in stores
	namespace(store) == ns
	count(required_for_store(store)) > 0
}

holds(obj, text) if walk(obj, [_, text])

deny contains msg if {
	some key, job in cron_jobs
	endswith(key, "-restore-test")
	holds(job, backup_secret)
	msg := sprintf("CronJob %s reads Secret %s, whose key can delete each backup: read Secret %s", [key, backup_secret, restore_secret])
}

deny contains msg if {
	some t in templates
	holds(t.cluster, backup_secret)
	msg := sprintf("scratch Cluster %s reads Secret %s, whose key can delete each backup: read Secret %s", [t.cluster.metadata.name, backup_secret, restore_secret])
}

deny contains msg if {
	some key, job in cron_jobs
	endswith(key, "/k8up-restore-test")
	not holds(job, restore_secret)
	msg := sprintf("CronJob %s does not read Secret %s, the read-only key of the object store", [key, restore_secret])
}

deny contains msg if {
	some r in recoveries
	not stores[r.store]
	msg := sprintf("scratch Cluster %s recovers from ObjectStore %s, which the render does not hold", [r.cluster, r.store])
}

deny contains msg if {
	some r in recoveries
	store_secrets(stores[r.store]) != {restore_secret}
	msg := sprintf("scratch Cluster %s recovers from ObjectStore %s with a Secret that is not %s, the read-only key of the object store", [r.cluster, r.store, restore_secret])
}

deny contains msg if {
	some r in recoveries
	path := store_path(stores[r.store])
	not path in written_paths(r.namespace)
	msg := sprintf("ObjectStore %s reads %s, which no Cluster writes, so the restore test proves no live backup", [r.store, path[1]])
}

# The minute of the day of a cron time with one minute and one hour.
minute_of_day(cron) := (to_number(fields[1]) * 60) + to_number(fields[0]) if {
	regex.match(`^\d{1,2} \d{1,2} `, cron)
	fields := split(cron, " ")
}

# K8up reads the times of a Schedule in the time zone of its pod, which is UTC.
outside_prune(job, prune) if {
	job.spec.timeZone == "Etc/UTC"
	after := ((minute_of_day(job.spec.schedule) - minute_of_day(prune)) + 1440) % 1440
	after >= minutes_after_prune
	((after * 60) + job.spec.startingDeadlineSeconds) + job.spec.jobTemplate.spec.activeDeadlineSeconds <= 86400
}

deny contains msg if {
	some obj in of_kind("k8up.io", "Schedule")
	prune := obj.spec.prune.schedule
	key := sprintf("%s/k8up-restore-test", [namespace(obj)])
	not outside_prune(cron_jobs[key], prune)
	cron_jobs[key]
	msg := sprintf("CronJob %s can run at the time of the prune of K8up Schedule %s (%s): it reads the repository with no lock, so set the time zone Etc/UTC, start it 14 h or more after the prune, and let the start deadline and the run end before the next prune", [key, name(obj), prune])
}

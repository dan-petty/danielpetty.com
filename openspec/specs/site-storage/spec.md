# site-storage Specification

## Purpose

The class and the access mode of the volumes of the site on the k3s homelab, so the Pixelfed and event stream pods can start on another storage node when their node is down.

## Requirements

### Requirement: The site volumes on the replicated class
The claims `pixelfed-storage`, `pixelfed-valkey-data` and `event-stream-data` SHALL name the class `longhorn`, `pixelfed-storage` SHALL have the access mode `ReadWriteMany`, and each pod that mounts one of them SHALL require the label `node.longhorn.io/create-default-disk=true`.

#### Scenario: Render of the site
- **WHEN** `kubectl kustomize k8s` runs
- **THEN** the three claims show `storageClassName: longhorn`, `pixelfed-storage` shows `accessModes: [ReadWriteMany]`, and the web, horizon, scheduler, Valkey and event stream Deployments, the setup Job and the gallery CronJob require the storage-node label

# Tasks

## 1. Name the class, the access mode and the node label

Kind: manifests.

- [x] 1.1 Set the class `longhorn` on the three claims, `ReadWriteMany` on `pixelfed-storage`, and the storage-node label on each workload that mounts them.
  - Verification: `$ kubectl kustomize k8s`

## Workflow follow-up

- After the merge: move `danielpetty-com-pixelfed/pixelfed-valkey-data` and `danielpetty-com-pixelfed/pixelfed-storage` (`--access-mode ReadWriteMany`); move `danielpetty-com/event-stream-data` in a `baseline` window that the owner approves. Check the site and the gallery, and record the result on the issue.

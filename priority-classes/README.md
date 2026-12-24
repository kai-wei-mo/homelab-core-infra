# priority-classes

Cluster-scoped `PriorityClass` resources for the homelab k3s cluster.

## Classes

| Name | Value | Preempts lower | Used by |
|------|-------|----------------|---------|
| `homelab-critical` | 1000000 | Yes | cert-manager, cloudflare-tunnel-remote, cloudnative-pg, kyverno (admission controller), sealed-secrets |
| `homelab-high` | 100000 | Yes | blackbox-exporter, cluster-autoscaler-aws, fluentbit, fluentbit-eventrouter, harbor (core, registry, database, redis), kasa-autoscaler, keda, keda-http-add-on, loki (except canary), minio (except console), node-exporter, prometheus, reflector |
| `homelab-normal` | 0 | Yes | Everything that does not set `priorityClassName` |
| `homelab-low` | -1000 | No | fx-watchdog, github-actions-runners (runner pods), krr, loki (canary), policy-reporter, price_watcher, qbittorrent, youtube-song-detect |

`homelab-normal` is the global default, so only the exceptions set `priorityClassName`.

`preemptionPolicy` controls whether a pending pod may evict lower-priority pods. It does not protect a pod from being evicted.

Priority is copied into a pod at creation. `value` and `preemptionPolicy` are immutable, so Argo CD recreates the classes when they change (`Force=true,Replace=true`). Restart the pods that use a class to pick up the change.

Built-in `system-cluster-critical` / `system-node-critical` are not redefined here.

## Argo CD sync waves

Keep a small set of wave bands (avoid one-off numbers like `-2`):

| Wave | Meaning |
|------|---------|
| `-99` | Cluster primitives (this app; later StorageClass, etc.) |
| `-1` | CRDs / operators |
| `0` | Dependents / default |
| `1` | Workloads |

This Application is sync-wave `-99` so classes exist before the workloads that reference them. Pods that name a missing PriorityClass fail admission.

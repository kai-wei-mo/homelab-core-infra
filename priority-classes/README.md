# priority-classes

Cluster-scoped `PriorityClass` resources for the homelab k3s cluster.

No workloads set `priorityClassName` yet — assignment is a follow-up.

## Classes

| Name | Value | Preemption | Intended use |
|------|-------|------------|--------------|
| `homelab-critical` | 1000000 | Never | Platform that must stay up (sealed-secrets, cert-manager, CNPG operator, tunnel) |
| `homelab-high` | 100000 | Never | Observability / core data path (prometheus, loki, minio, fluentbit) |
| `homelab-normal` | 0 | Never | Default apps (media, home-assistant, plane, etc.) |
| `homelab-low` | -1000 | PreemptLowerPriority | Batch / best-effort (CI runners, demos, scrapers, one-off jobs) |

All classes use `globalDefault: false`. Unassigned pods keep Kubernetes default priority `0`.

Built-in `system-cluster-critical` / `system-node-critical` are not redefined here.

## Argo CD sync waves

Keep a small set of wave bands (avoid one-off numbers like `-2`):

| Wave | Meaning |
|------|---------|
| `-99` | Cluster primitives (this app; later StorageClass, etc.) |
| `-1` | CRDs / operators |
| `0` | Dependents / default |
| `1` | Workloads |

This Application is sync-wave `-99` so classes exist before wave `-1` operators that may later reference them. Pods that name a missing PriorityClass fail admission.

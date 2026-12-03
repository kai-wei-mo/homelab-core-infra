# keda-http-add-on

[KEDA HTTP add-on](https://keda.sh/docs/latest/scalers/http-add-on/) so an ingress can scale a workload from zero.

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh keda-http-add-on
```

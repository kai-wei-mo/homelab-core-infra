# grafana-dashboards

Dashboard JSON ConfigMaps labeled `grafana_dashboard: "1"` for Grafana's k8s-sidecar.

Sources: https://grafana.com/grafana/dashboards/

| File | Upstream |
| --- | --- |
| `smartctl-exporter.json` | [SMARTctl Exporter Dashboard](https://grafana.com/grafana/dashboards/22604) (rev 4), datasource variable adapted to `ds_prometheus` |

```bash
kubectl kustomize . | head
```

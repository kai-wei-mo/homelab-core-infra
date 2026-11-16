# krr

[Kubernetes Resource Recommender (KRR)](https://github.com/robusta-dev/krr) CronJob. Reads metrics from in-cluster Prometheus and reports recommended changes to resource utilization.

A summary is posted to Discord via webhook. After each successful scan, recommendations are also pushed to an in-cluster [Pushgateway](https://github.com/prometheus/pushgateway) (`krr-pushgateway`) as `krr_recommended_*` gauges for the Grafana KRR dashboard.


## Manual run (using krr directly)

```bash
krr simple \
  --prometheus-url https://prometheus.home.chaewon.io \
  --history_duration 336 \
  --namespace '.*' \
  --selector 'rightsizing.chaewon.io/exclude!=true'
```


## Manual run (trigger CronJob)

```bash
kubectl -n monitoring create job --from=cronjob/krr krr-manual-$(date +%s)
```

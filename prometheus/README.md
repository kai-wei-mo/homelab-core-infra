# prometheus

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh prometheus
```

## Host SMART scrapes

`scrapeconfig-smartctl-exporter.yaml` is a Prometheus Operator `ScrapeConfig`
(`release: prometheus`) that scrapes Ansible-managed `smartctl_exporter`s.

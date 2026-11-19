# policy-reporter

[Policy Reporter](https://kyverno.github.io/policy-reporter/) UI and metrics for Kyverno
`PolicyReport` / `ClusterPolicyReport` results.

UI: https://policy-reporter.home.chaewon.io/

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh policy-reporter
```

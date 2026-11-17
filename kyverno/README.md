# kyverno

[Kyverno](https://kyverno.io/) admission controller.
Policies live in a separate Argo CD app: [`../kyverno-policies`](../kyverno-policies).

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh kyverno
```

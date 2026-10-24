# github-actions-runners

Ephemeral self-hosted runners with rootless BuildKit (`BUILDKIT_HOST`). Sealed `github-app` from App `chaewon-actions-runners`.

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh github-actions-runners
```

# github-actions-runners

Ephemeral self-hosted runners with rootless BuildKit (`BUILDKIT_HOST`). Sealed `github-app` from App `chaewon-actions-runners`.

Additional runner scale sets are defined per repo. This is because I don't want to move my repos into a GitHub Organization (which would allow a single runner scale set to be shared across multiple repositories and is what you'd see in most organizations).

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh github-actions-runners
```

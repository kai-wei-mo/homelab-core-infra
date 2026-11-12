# agentgateway

Authenticated entry point for the homelab MCP servers, and later LLM inference.

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh agentgateway
```

## Setup

Fill `secrets.yaml.template`, seal it to `sealed-mcp-callers.yaml`, and add that file to `kustomization.yaml`. Those caller tokens must match `caller-token` in mcp-grafana and mcp-argocd.

JWT private key is `jwt/private.pem` (gitignored). The public JWKS is in `policy-jwt.yaml`.

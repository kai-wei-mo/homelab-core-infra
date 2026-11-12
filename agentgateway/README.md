# agentgateway

Authenticated entry point for the homelab MCP servers, and later LLM inference.

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh agentgateway
```

## Setup

JWT private key is `jwt/private.pem` (gitignored). The public JWKS is in `policy-jwt.yaml`.

As each MCP server is deployed, add its backend target, NetworkPolicy egress, tool-access policy, and caller SealedSecret (see `secrets.yaml.template`).

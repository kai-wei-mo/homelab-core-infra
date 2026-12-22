# agentgateway

Authenticated entry point for the homelab MCP servers, and later LLM inference.

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh agentgateway
```

## Setup

Fill `secrets.yaml.template`, seal it to `sealed-mcp-callers.yaml`, and add that file to `kustomization.yaml`. Grafana/Argo CD caller tokens must match `caller-token` in mcp-grafana and mcp-argocd. Plane uses `plane-mcp-caller` (`token` = Plane API key, `workspace-slug` = workspace) injected into Plane's header-auth MCP mount.

The `aws` target is the AWS-managed [AWS MCP Server](https://docs.aws.amazon.com/agent-toolkit/latest/userguide/mcp-server.html), so it has no `mcp-*` folder. agentgateway signs requests with `aws-mcp-caller`, the access key of the IAM user from `terraform-aws/mcp-aws` (`terraform output -json access_key`). That user's IAM policies decide what the tools can do.

JWT private key is `jwt/private.pem` (gitignored). The public JWKS is in `policy-jwt.yaml`.

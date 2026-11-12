# mcp-kubernetes

Read-only MCP server for the cluster API, reached only through agentgateway.

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh mcp-kubernetes
```

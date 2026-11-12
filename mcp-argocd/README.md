# mcp-argocd

Read-only MCP server for in-cluster Argo CD, reached only through agentgateway.

## Setup

In Argo CD (Ansible), set `accounts.mcp: apiKey` and a read-only role on `argocd-rbac-cm`. Token: `argocd account generate-token --account mcp`.

Fill `secrets.yaml.template`, seal it to `sealed-mcp-argocd.yaml`, and add that file to `kustomization.yaml`. `caller-token` must match Secret `argocd-mcp-caller` in `agentgateway-system`.

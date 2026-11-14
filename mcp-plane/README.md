# mcp-plane

MCP server for [Plane CE](../plane), reached only through agentgateway.

## Setup

1. Create a Plane API token (Workspace Settings → API tokens) for workspace `homelab`.
2. Fill `agentgateway/secrets.yaml.template` (`plane-mcp-caller`: `token` = PAT,
   `workspace-slug` = `homelab`), re-seal to `sealed-mcp-callers.yaml`.

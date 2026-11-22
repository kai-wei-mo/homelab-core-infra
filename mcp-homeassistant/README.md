# mcp-homeassistant

MCP server for in-cluster Home Assistant, reached only through agentgateway.

## Setup

1. Finish Home Assistant onboarding at https://ha.home.chaewon.io.
2. Create a dedicated local-only admin user and a long-lived access token.
3. Fill `secrets.yaml.template`, seal it to `sealed-mcp-homeassistant.yaml`, and ensure that file is listed in `kustomization.yaml`.

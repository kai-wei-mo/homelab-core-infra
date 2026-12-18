# mcp-grafana

MCP server for in-cluster Grafana, reached only through agentgateway.

## Setup

Grafana service account `mcp-grafana`, role Viewer, with Edit only on folder UID `mcp-writable`. The folder is provisioned from `grafana/values-custom.yaml`; the service account, its token and the folder permission live in Grafana's database and are set by hand.

Fill `secrets.yaml.template`, seal it to `sealed-mcp-grafana.yaml`, and add that file to `kustomization.yaml`. `caller-token` must match Secret `grafana-mcp-caller` in `agentgateway-system`.

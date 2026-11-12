# agentgateway-crds

CRDs for AgentgatewayBackend, AgentgatewayPolicy, AgentgatewayParameters, and AgentgatewayModel.

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml). Keep the version in step with `agentgateway/helm.yaml`.

```bash
./scripts/render-helm.sh agentgateway-crds
```

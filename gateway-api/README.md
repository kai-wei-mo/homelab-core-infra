# gateway-api

Kubernetes Gateway API CRDs, standard channel **v1.7.0**. agentgateway needs these before it can start.

`standard-install.yaml` is the upstream release file, unchanged:
https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.7.0/standard-install.yaml

Argo CD sync wave `-1`.

## Before the first sync

k3s can ship Gateway API CRDs with its bundled Traefik. Check whether they are already installed, and who owns them:

```bash
kubectl get crd gateways.gateway.networking.k8s.io \
  -o jsonpath='{.metadata.annotations.gateway\.networking\.k8s\.io/bundle-version}{"\n"}{.metadata.labels}{"\n"}'
```

If k3s or Helm already manages them, decide which owner keeps them before you let Argo CD take over.

## Upgrade

Renovate does not track this file. To bump it by hand:

```bash
V=1.7.0
curl -sSfL -o gateway-api/standard-install.yaml \
  "https://github.com/kubernetes-sigs/gateway-api/releases/download/v${V}/standard-install.yaml"
echo "$V" > gateway-api/VERSION
```

Before you bump it, check the agentgateway release notes for the Gateway API versions it supports.

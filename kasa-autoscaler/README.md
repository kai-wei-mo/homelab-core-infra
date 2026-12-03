# kasa-autoscaler

Turns on TP-Link Kasa plugs when a pod needs that node, and off after the node is idle.

Set `PLUG_ALIAS` in `configmap.yaml` to the plugs' name in the Kasa app.

Seal the TP-Link account:

```bash
kubectl create secret generic kasa-autoscaler -n kasa-autoscaler \
  --from-literal=username='...' \
  --from-literal=password='...' \
  --dry-run=client -o json \
| kubeseal --format yaml > sealed-secrets.yaml
```

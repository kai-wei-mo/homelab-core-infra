## Alertmanager

Alertmanager manages alerts from Prometheus rules. This includes silencing, inhibition, aggregation, and sending out notifications via methods such as email, on-call notification systems, and chat platforms.

## Discord webhooks

To rotate a webhook, regenerate the SealedSecret:

```bash
kubectl create secret generic alertmanager-discord-webhooks -n monitoring \
  --from-literal=critical='https://discord.com/api/webhooks/...' \
  --from-literal=high='https://discord.com/api/webhooks/...' \
  --from-literal=medium='https://discord.com/api/webhooks/...' \
  --from-literal=low='https://discord.com/api/webhooks/...' \
  --from-literal=info='https://discord.com/api/webhooks/...' \
  --dry-run=client -o json \
| kubeseal --format yaml > sealed-discord-webhooks.yaml
```

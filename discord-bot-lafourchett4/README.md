# discord-bot-lafourchett4

## Secrets

Rotate with:

```bash
kubectl create secret generic discord-bot-lafourchett4 -n discord-bot-lafourchett4 \
  --from-literal=discord-bot-token='...' \
  --from-literal=owner-id='...' \
  --from-literal=openai-api-key='...' \
  --from-literal=anthropic-api-key='...' \
  --dry-run=client -o json \
| kubeseal --format yaml > sealed-secrets.yaml
```

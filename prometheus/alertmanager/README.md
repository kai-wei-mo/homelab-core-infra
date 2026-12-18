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

## Paging

`severity: critical` pages through PagerDuty. `Watchdog` pings healthchecks.io every minute; when the pings stop, healthchecks.io pages through PagerDuty, so a dead cluster, Alertmanager or internet connection still wakes you.

The `paging` AlertmanagerConfig reads the `alertmanager-paging` Secret. The operator rejects the config until that Secret exists, and `AlertmanagerConfigRejected` fires on Discord.

1. PagerDuty: create a service with an Events API v2 integration and copy its integration key. In the iOS app, allow Critical Alerts and turn them on for high-urgency notifications.
2. healthchecks.io: create a check with period 1m and grace 5m, and add PagerDuty as its integration. Copy its ping URL.
3. Seal both:

```bash
kubectl create secret generic alertmanager-paging -n monitoring \
  --from-literal=pagerduty-routing-key='...' \
  --from-literal=healthchecks-ping-url='https://hc-ping.com/...' \
  --dry-run=client -o json \
| kubeseal --format yaml > sealed-paging.yaml
```

Then add `alertmanager/sealed-paging.yaml` to `prometheus/kustomization.yaml`.

## Silences

Silence a node that is off on purpose for a while, for example:

```bash
curl -sk https://alertmanager.home.chaewon.io/api/v2/silences -H 'Content-Type: application/json' -d "{
  \"matchers\": [{\"name\": \"node\", \"value\": \"mac-mini-i5\", \"isRegex\": false, \"isEqual\": true}],
  \"startsAt\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\",
  \"endsAt\": \"$(date -u -v+14d +%Y-%m-%dT%H:%M:%SZ)\",
  \"createdBy\": \"kwm\", \"comment\": \"mac mini off\"}"
```

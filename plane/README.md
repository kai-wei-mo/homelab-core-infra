# plane

Plane Community Edition — self-hosted issue tracking (Jira-like).

**URL**: https://plane.home.chaewon.io

For first-time setup, open `/god-mode/` directly.

`assign_cluster_ip: true` is required so Traefik does not 503 on `/api/*` (chart default is headless).

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh plane
```

## Secrets

The Terraform plane-backup output has the AWS credentials for the backup CronJob. Create a sealed secret with them:

```bash
kubectl create secret generic plane-backup-secrets -n plane \
  --from-literal=AWS_ACCESS_KEY_ID="$(terraform output -json access_key | jq -r .id)" \
  --from-literal=AWS_SECRET_ACCESS_KEY="$(terraform output -json access_key | jq -r .secret)" \
  --dry-run=client -o yaml \
  | kubeseal --format yaml > sealed-plane-backup-secrets.yaml
```

## Backup

| What | Where in the bucket | Kept |
|---|---|---|
| Postgres | `postgres/plane.dump` | Newest always, replaced dumps for 14 days |
| Uploads | `uploads/` | Forever, including files deleted in Plane |

Redis and RabbitMQ are not backed up.

`SECRET_KEY` in `plane-app-secrets` decrypts saved instance settings, such as SMTP and OAuth credentials. It is not in the bucket. Recovering from losing the whole cluster also needs the Sealed Secrets controller's private key.

### Restore

List the dumps and download one. Leave out `--version-id` for the newest.

```bash
aws s3api list-object-versions --bucket kwm-plane-backup --prefix postgres/plane.dump \
  --query 'Versions[].[LastModified,Size,VersionId]' --output table
aws s3api get-object --bucket kwm-plane-backup --key postgres/plane.dump --version-id VERSION_ID plane.dump
```

To check a dump without touching Plane:

```bash
docker run -d --name plane-restore-test -e POSTGRES_USER=plane -e POSTGRES_PASSWORD=test postgres:15.7-alpine
sleep 5
docker exec -i plane-restore-test pg_restore --exit-on-error --no-owner -U plane -d plane < plane.dump
docker exec plane-restore-test psql -U plane -c 'select count(*) from issues'
docker rm -f plane-restore-test
```

To replace the live database, first turn off Argo auto-sync for Plane, or it scales the apps back up partway through:

```bash
APPS="deploy/plane-api-wl deploy/plane-worker-wl deploy/plane-beat-worker-wl deploy/plane-live-wl"
kubectl -n plane scale --replicas=0 $APPS
kubectl -n plane exec -i plane-pgdb-wl-0 -- sh -c \
  'pg_restore --exit-on-error --clean --if-exists --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < plane.dump
kubectl -n plane scale --replicas=1 $APPS
```

To put uploads back, use the MinIO credentials and bucket name from the `plane-doc-store-secrets` Secret:

```bash
aws s3 sync s3://kwm-plane-backup/uploads/ ./uploads/
kubectl -n plane port-forward svc/plane-minio 9000:9000 &
AWS_ACCESS_KEY_ID=... AWS_SECRET_ACCESS_KEY=... \
  aws --endpoint-url http://localhost:9000 s3 sync ./uploads/ s3://BUCKET_NAME/
```

Turn Argo auto-sync back on when done.

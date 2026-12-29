# immich-private

[Immich](https://immich.app/) (self-hosted photos) on Kubernetes: official Helm chart plus CloudNativePG for PostgreSQL with VectorChord.

## Prerequisites

- **CloudNative-PG** Application synced first ([`argocd/applications/cloudnative-pg.yaml`](../argocd/applications/cloudnative-pg.yaml)); this Argo CD Application uses sync wave `1` so the operator is already on the cluster.
- **Database password**: [`sealed-db-owner-secret.yaml`](sealed-db-owner-secret.yaml) (Sealed Secret) supplies credentials for CNPG bootstrap and Immich `DB_*` env vars. To rotate after bootstrap, re-seal with [kubeseal](https://github.com/bitnami-labs/sealed-secrets), sync, `ALTER USER immich WITH PASSWORD '…'` in Postgres, then restart Immich workloads. Changing the secret alone only affects a not-yet-bootstrapped `Cluster`.

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh immich-private
```

## Secrets

The Terraform `immich-backup` output has the AWS credentials for the backup CronJob. The sealed secret also holds `RESTIC_PASSWORD` and `DISCORD_WEBHOOK_URL`. Create it with:

```bash
kubectl create secret generic immich-private-backup -n immich-private \
  --from-literal=AWS_ACCESS_KEY_ID="$(terraform output -json access_keys | jq -r .immich_private.id)" \
  --from-literal=AWS_SECRET_ACCESS_KEY="$(terraform output -json access_keys | jq -r .immich_private.secret)" \
  --from-literal=RESTIC_PASSWORD='...' \
  --from-literal=DISCORD_WEBHOOK_URL='https://discord.com/api/webhooks/...' \
  --dry-run=client -o yaml \
  | kubeseal --format yaml > sealed-backup-secret.yaml
```

## Storage

This instance is an external library. Originals stay on `/mnt/seagate/immich2` and are indexed in place. `/var/lib/immich2` stores thumbnails, transcodes, and database dumps only.

## Backup

Immich itself dumps the database daily at 02:00 UTC into `/data/backups`. Filenames look like `immich-db-backup-20261117T020000-….sql.gz`. The dump is metadata only, not the photos.

Restore a snapshot onto a machine that has the password and the access key:

```bash
restic -r s3:s3.us-east-1.amazonaws.com/kwm-immich-private-backup snapshots
restic -r s3:s3.us-east-1.amazonaws.com/kwm-immich-private-backup restore latest --target /restore
```

The files come back under `/restore/var/lib/immich2`.

### First-time setup

The backup job never creates the restic repository. It fails if the repository is missing, so a wiped bucket is noticed while S3 still holds the old versions (30 days). For a new, empty bucket, create it once by hand with the same password and access key:

```bash
restic -r s3:s3.us-east-1.amazonaws.com/kwm-immich-private-backup init
```

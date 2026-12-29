# calibre-web

Hosts Calibre-Web to upload, store, browse, and send books to Kindle.

Add books via UI only (not via `/import`). Send them to Kindle via SMTP. Read books only via Kindle app, they can be read on Calibre-Web too but then reading progress is not synced with Kindle. (This could be done with Whispersync but I don't want to do that.)

[Brevo SMTP](https://docs.brevo.com/smtp/how-to-send-emails-using-brevo-smtp/) is my choice of SMTP (free).

DB backups are done with [Restic](https://restic.net/).

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh calibre-web
```

## Secrets

The Terraform `calibre-backup` output has the AWS credentials for the backup CronJob. The sealed secret also holds `RESTIC_PASSWORD` and `DISCORD_WEBHOOK_URL`. Create it with:

```bash
kubectl create secret generic calibre-web-backup -n calibre-web \
  --from-literal=AWS_ACCESS_KEY_ID="$(terraform output -json access_keys | jq -r .calibre_web.id)" \
  --from-literal=AWS_SECRET_ACCESS_KEY="$(terraform output -json access_keys | jq -r .calibre_web.secret)" \
  --from-literal=RESTIC_PASSWORD='...' \
  --from-literal=DISCORD_WEBHOOK_URL='https://discord.com/api/webhooks/...' \
  --dry-run=client -o yaml \
  | kubeseal --format yaml > sealed-backup-secret.yaml
```

## First-time setup

The backup job never creates the restic repository, and fails if the repository is missing.
For a new, empty bucket, create it once by hand with the same password and access key as the CronJob:

```bash
restic -r s3:s3.us-east-1.amazonaws.com/kwm-calibre-web-backup init
```

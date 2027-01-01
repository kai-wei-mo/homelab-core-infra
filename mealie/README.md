# mealie

[Mealie](https://mealie.io/) recipe manager.
[https://mealie.home.chaewon.io](https://mealie.home.chaewon.io)

## Dependencies

- The S3 bucket and its access key come from [terraform/mealie-backup](https://github.com/kai-wei-mo/terraform/tree/main/mealie-backup).

## Secrets

```bash
kubectl create secret generic mealie-backup -n mealie \
  --from-literal=AWS_ACCESS_KEY_ID="$(terraform -chdir=../../terraform/mealie-backup output -raw access_key_id)" \
  --from-literal=AWS_SECRET_ACCESS_KEY="$(terraform -chdir=../../terraform/mealie-backup output -raw secret_access_key)" \
  --from-literal=RESTIC_PASSWORD='...' \
  --dry-run=client -o yaml \
  | kubeseal --format yaml > sealed-backup-secret.yaml
```

Keep `RESTIC_PASSWORD` somewhere outside the cluster. The backups cannot be restored without it.

## Backup

The job never creates the repository. For a new, empty bucket, create it once by hand with the same password and access key:

```bash
restic -r s3:s3.us-east-1.amazonaws.com/kwm-mealie-backup init
```

To restore, run:

```bash
restic -r s3:s3.us-east-1.amazonaws.com/kwm-mealie-backup restore latest --target /restore
```

Copy `/restore/data` and `/restore/snapshot/mealie.db` into the volume, owned by `911:911`, while Mealie is scaled down.

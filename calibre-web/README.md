# calibre-web

Hosts Calibre-Web on the homelab so you can browse, upload, and send books to Kindle.

Add books via UI only (not via `/import`). They are sent to Kindle via SMTP. Read books only via Kindle app, they can be read on Calibre-Web too but then reading progress is not synced with Kindle. This could be done with Whispersync but I don't want to do that.

[Brevo SMTP](https://docs.brevo.com/smtp/how-to-send-emails-using-brevo-smtp/) is my choice of SMTP (free).

DB backups are done with [Restic](https://restic.net/).

## Regenerate `install.yaml`

Chart version and render flags live in [`helm.yaml`](helm.yaml).

```bash
./scripts/render-helm.sh calibre-web
```

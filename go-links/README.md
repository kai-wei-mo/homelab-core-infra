# go-links

Short names that redirect to longer URLs, using only Traefik (no pods).

| Type | Opens |
| --- | --- |
| `ticket/HL-123`, `tickets/HL-123` | https://plane.home.chaewon.io/homelab/browse/HL-123 |
| `go/grafana`, `go/graf` | https://grafana.home.chaewon.io |
| `go/immich` | https://immich.home.chaewon.io |
| `go/immich-private`, `go/immichprivate` | https://immich-private.home.chaewon.io |
| `go/jellyfin` | https://jellyfin.home.chaewon.io |
| `go/argocd`, `go/argo` | https://argocd.home.chaewon.io |
| `go/plane`, `go/ticket`, `go/tickets`, `go/jira` | https://plane.home.chaewon.io |
| `go/calibre-web`, `go/calibreweb`, `go/calibre`, `go/books`, `go/book` | https://books.home.chaewon.io |
| `go/milan`, `go/rome`, `go/shanghai`, `go/beijing` | the matching vault app, e.g. https://milan.home.chaewon.io |

TODO: Add go links for specific dashboards later.

## DNS

In the `terraform` repo:

- **`cloudflare/`:** records for `go.go`, `ticket.go` and `tickets.go`, pointing
  to the same address as `*.home`.
- **`tailscale/`:** `go.chaewon.io` as a search domain, so `ticket` is looked up
  as `ticket.go.chaewon.io`.

Do not use `home.chaewon.io` as the search domain or add a `*.go` wildcard.
Pods can inherit search domains from their node, and with a wildcard behind one,
outside names such as `github.com` could resolve to Traefik.

These names are `http://` only. No public certificate can cover `ticket`.

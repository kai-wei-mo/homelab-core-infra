#!/usr/bin/env bash
# Regenerate values-default.yaml and install.yaml from an app's helm.yaml.
# Usage:
#   ./scripts/render-helm.sh <app-dir> [<app-dir> ...]
#   ./scripts/render-helm.sh --all
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if ! command -v helm >/dev/null 2>&1; then
  echo "error: helm is required" >&2
  exit 1
fi
if ! command -v yq >/dev/null 2>&1; then
  echo "error: yq (mikefarah) is required" >&2
  exit 1
fi

HELM_APPS=(
  agentgateway
  agentgateway-crds
  audiobookshelf
  blackbox-exporter
  calibre-web
  github-actions-runner-systems
  github-actions-runners
  cert-manager
  cloudflare-tunnel-remote
  cluster-autoscaler-aws
  cloudnative-pg
  fluentbit
  fluentbit-eventrouter
  grafana
  harbor
  immich
  immich-private
  jellyfin
  jenkins
  keda
  keda-http-add-on
  kyverno
  loki
  mcp-kubernetes
  minio
  node-exporter
  plex
  plane
  policy-reporter
  prometheus
  qbittorrent
  reflector
  sealed-secrets
)

render_app() {
  local app="$1"
  local dir="$ROOT/$app"
  local meta="$dir/helm.yaml"

  if [[ ! -f "$meta" ]]; then
    echo "error: missing $meta" >&2
    return 1
  fi

  echo "==> rendering $app"

  local source version releaseName namespace includeCrds
  source="$(yq -r '.source' "$meta")"
  version="$(yq -r '.version' "$meta")"
  releaseName="$(yq -r '.releaseName' "$meta")"
  namespace="$(yq -r '.namespace // ""' "$meta")"
  includeCrds="$(yq -r '.includeCrds // false' "$meta")"

  local chart_ref
  case "$source" in
    oci)
      chart_ref="$(yq -r '.chart' "$meta")"
      ;;
    repo)
      local repository repoName chart
      repository="$(yq -r '.repository' "$meta")"
      repoName="$(yq -r '.repoName' "$meta")"
      chart="$(yq -r '.chart' "$meta")"
      helm repo add "$repoName" "$repository" >/dev/null 2>&1 || true
      if ! helm repo update "$repoName" >/dev/null 2>&1; then
        echo "    warning: helm repo update failed for $repoName; using cached index" >&2
      fi
      chart_ref="${repoName}/${chart}"
      ;;
    *)
      echo "error: unknown source '$source' in $meta" >&2
      return 1
      ;;
  esac

  (
    cd "$dir"
    helm show values "$chart_ref" --version "$version" > values-default.yaml

    local -a template_args=(
      template "$releaseName" "$chart_ref"
      --version "$version"
    )
    if [[ -n "$namespace" && "$namespace" != "null" ]]; then
      template_args+=(-n "$namespace")
    fi
    if [[ "$includeCrds" == "true" ]]; then
      template_args+=(--include-crds)
    fi

    local n values_count
    values_count="$(yq -r '.valuesFiles | length' "$meta")"
    for ((n = 0; n < values_count; n++)); do
      template_args+=(-f "$(yq -r ".valuesFiles[$n]" "$meta")")
    done

    local api_count
    api_count="$(yq -r '.apiVersions // [] | length' "$meta")"
    for ((n = 0; n < api_count; n++)); do
      template_args+=(--api-versions "$(yq -r ".apiVersions[$n]" "$meta")")
    done

    local set_count
    set_count="$(yq -r '.setFiles // [] | length' "$meta")"
    for ((n = 0; n < set_count; n++)); do
      local key file
      key="$(yq -r ".setFiles[$n].key" "$meta")"
      file="$(yq -r ".setFiles[$n].file" "$meta")"
      template_args+=(--set-file "${key}=${file}")
    done

    helm "${template_args[@]}" > install.yaml

    # Extra scale sets share valuesFiles and differ by release name and GitHub repo.
    # Each writes install-<releaseName>.yaml next to install.yaml.
    local extra_count
    extra_count="$(yq -r '.additionalReleases // [] | length' "$meta")"
    local n_extra
    for ((n_extra = 0; n_extra < extra_count; n_extra++)); do
      local extra_release extra_url
      extra_release="$(yq -r ".additionalReleases[$n_extra].releaseName" "$meta")"
      extra_url="$(yq -r ".additionalReleases[$n_extra].githubConfigUrl" "$meta")"
      if [[ -z "$extra_release" || "$extra_release" == "null" || -z "$extra_url" || "$extra_url" == "null" ]]; then
        echo "error: additionalReleases[$n_extra] in $meta needs releaseName and githubConfigUrl" >&2
        return 1
      fi
      local -a extra_args=("${template_args[@]}")
      extra_args[1]="$extra_release"
      # The chart uses runnerScaleSetName as the Kubernetes object name.
      # Keep that unique per repo, then point the GitHub scale set name back
      # at homelab so workflows can keep runs-on: homelab.
      extra_args+=(--set "githubConfigUrl=${extra_url}" --set "runnerScaleSetName=${extra_release}")
      helm "${extra_args[@]}" > "install-${extra_release}.yaml"
      yq eval-all '(select(.kind == "AutoscalingRunnerSet") | .spec.runnerScaleSetName) = "homelab"' -i "install-${extra_release}.yaml"
      echo "    wrote $app/install-${extra_release}.yaml"
    done

    # Plane injects `timestamp: {{ now }}` into pod template annotations.
    # Drop them because they force needless rollouts/churn and break Jobs
    # (spec.template is immutable).
    if [[ "$app" == "plane" ]] && grep -q '^[[:space:]]*timestamp:' install.yaml; then
      grep -v '^[[:space:]]*timestamp:' install.yaml > install.yaml.tmp
      mv install.yaml.tmp install.yaml
    fi
  )

  echo "    wrote $app/values-default.yaml and $app/install.yaml"
}

targets=()
if [[ "${1:-}" == "--all" ]]; then
  targets=("${HELM_APPS[@]}")
elif [[ $# -eq 0 ]]; then
  echo "usage: $0 <app-dir> [<app-dir> ...] | --all" >&2
  exit 1
else
  for arg in "$@"; do
    # Accept "immich" or "immich/" or absolute paths under ROOT
    arg="${arg#./}"
    arg="${arg%/}"
    targets+=("$(basename "$arg")")
  done
fi

for app in "${targets[@]}"; do
  render_app "$app"
done

#!/usr/bin/env bash
set -euo pipefail

# extract-images.sh — Statically discover all container images required by a Quartz deployment
# without needing a running cluster. Outputs an updated image-manifest.json.
#
# Usage:
#   ./scripts/extract-images.sh [--quartz-values <path>] [--bigbang-version <tag>] [--output <path>]
#
# Environment:
#   QUARTZ_VALUES_PATH  - path to quartz chart/values.yaml (default: ../quartz/chart/values.yaml)
#   BIGBANG_VERSION     - BigBang chart version tag (auto-detected from values if not set)
#   OUTPUT_PATH         - output manifest path (default: src/ironbank/image-manifest.json)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Defaults
QUARTZ_VALUES_PATH="${QUARTZ_VALUES_PATH:-${SCRIPT_DIR}/../../quartz/chart/values.yaml}"
BIGBANG_VERSION="${BIGBANG_VERSION:-}"
OUTPUT_PATH="${OUTPUT_PATH:-${REPO_ROOT}/src/ironbank/image-manifest.json}"
BB_OCI_REGISTRY="${BB_OCI_REGISTRY:-oci://registry1.dso.mil/bigbang}"
BB_GIT_REPO="${BB_GIT_REPO:-https://repo1.dso.mil/big-bang/bigbang.git}"

# Parse CLI args
while [[ $# -gt 0 ]]; do
  case "$1" in
    --quartz-values) QUARTZ_VALUES_PATH="$2"; shift 2 ;;
    --bigbang-version) BIGBANG_VERSION="$2"; shift 2 ;;
    --output) OUTPUT_PATH="$2"; shift 2 ;;
    *) echo "Unknown arg: $1" >&2; exit 1 ;;
  esac
done

# Validate dependencies
for cmd in helm jq yq git; do
  command -v "$cmd" >/dev/null 2>&1 || { echo "ERROR: $cmd is required but not found" >&2; exit 1; }
done

if [[ ! -f "$QUARTZ_VALUES_PATH" ]]; then
  echo "ERROR: Quartz values file not found: $QUARTZ_VALUES_PATH" >&2
  exit 1
fi

# Auto-detect BigBang version from quartz values if not specified
if [[ -z "$BIGBANG_VERSION" ]]; then
  BIGBANG_VERSION=$(yq -r '.bigbang.git.tag // .bigbang.helmRepo.tag // ""' "$QUARTZ_VALUES_PATH" 2>/dev/null)
  if [[ -z "$BIGBANG_VERSION" ]]; then
    echo "ERROR: Could not detect BigBang version from values. Use --bigbang-version." >&2
    exit 1
  fi
fi

echo "=== Quartz Image Manifest Extraction ===" >&2
echo "  BigBang version: ${BIGBANG_VERSION}" >&2
echo "  Quartz values:   ${QUARTZ_VALUES_PATH}" >&2
echo "  Output:          ${OUTPUT_PATH}" >&2
echo "" >&2

# Load existing manifest for clobber preservation
EXISTING_MANIFEST="[]"
if [[ -s "$OUTPUT_PATH" ]]; then
  EXISTING_MANIFEST=$(jq -rc '.' "$OUTPUT_PATH" 2>/dev/null || echo "[]")
fi

# Collect all discovered images into a temp file
IMAGES_FILE=$(mktemp)
trap 'rm -f "$IMAGES_FILE" 2>/dev/null' EXIT

###############################################################################
# 1. BigBang Flux images (from base/flux/kustomization.yaml)
###############################################################################
echo "[1/5] Extracting Flux images from BigBang ${BIGBANG_VERSION}..." >&2
BB_TMPDIR=$(mktemp -d)
trap 'rm -rf "$BB_TMPDIR" "$IMAGES_FILE" 2>/dev/null' EXIT

git clone --depth 1 --branch "$BIGBANG_VERSION" --quiet -- "$BB_GIT_REPO" "$BB_TMPDIR" || {
  echo "ERROR: could not read BigBang ${BIGBANG_VERSION}; manifest not updated" >&2
  exit 1
}

if ! yq -e '.images | length > 0' "$BB_TMPDIR/base/flux/kustomization.yaml" >/dev/null; then
  echo "ERROR: missing BigBang Flux image list; manifest not updated" >&2
  exit 1
fi

yq -r '.images[] | .newName + ":" + .newTag' "$BB_TMPDIR/base/flux/kustomization.yaml" >> "$IMAGES_FILE"
echo "  Found $(yq -r '.images | length' "$BB_TMPDIR/base/flux/kustomization.yaml") Flux images" >&2

###############################################################################
# 2. BigBang package images (from OCI chart defaults)
###############################################################################
echo "[2/5] Extracting BigBang package images via helm show values..." >&2

# Get list of enabled packages and their chart versions from BigBang defaults
BB_VALUES="$BB_TMPDIR/chart/values.yaml"
if [[ -f "$BB_VALUES" ]]; then
  # Extract all helmRepo entries: chartName + tag
  # Format: chartName tag
  PACKAGES=$(yq -r '
    .. | select(has("helmRepo")) | .helmRepo |
    select(.chartName != null and .tag != null) |
    .chartName + " " + .tag
  ' "$BB_VALUES" 2>/dev/null | sort -u)

  if [[ -z "$PACKAGES" ]]; then
    echo "ERROR: no BigBang chart versions discovered; manifest not updated" >&2
    exit 1
  fi
  TOTAL=$(wc -l <<< "$PACKAGES")
  COUNT=0

  while IFS=' ' read -r chart_name chart_version; do
    [[ -z "$chart_name" ]] && continue
    COUNT=$((COUNT + 1))
    echo -ne "  [$COUNT/$TOTAL] ${chart_name}:${chart_version}...\r" >&2

    # Pull chart values and extract image repository+tag pairs
    if ! VALUES_OUTPUT=$(helm show values "${BB_OCI_REGISTRY}/${chart_name}" --version "$chart_version") || [[ -z "$VALUES_OUTPUT" ]]; then
      echo "ERROR: could not read BigBang chart ${chart_name}:${chart_version}; manifest not updated" >&2
      exit 1
    fi

    # Strategy: find all "repository:" lines and pair with nearby "tag:" lines
    # BigBang charts use the pattern:
    #   repository: ironbank/path/to/image  (or registry1.dso.mil/ironbank/...)
    #   [pullPolicy: ...]
    #   tag: vX.Y.Z
    echo "$VALUES_OUTPUT" | awk '
      /^\s*repository:/ {
        repo = $2
        gsub(/["'"'"']/, "", repo)
        # Skip empty, placeholder, or comment-only repos
        if (repo == "" || repo ~ /^#/) next
        pending_repo = repo
      }
      /^\s*tag:/ && pending_repo != "" {
        tag = $2
        gsub(/["'"'"']/, "", tag)
        if (tag == "" || tag == "null" || tag == "~" || tag ~ /^#/) { next }
        # Normalize: add registry1.dso.mil prefix if not already a full reference
        if (pending_repo !~ /^[a-z]+\.(dso|io|com|aws|dev|k8s)/ && pending_repo !~ /^registry/) {
          pending_repo = "registry1.dso.mil/" pending_repo
        }
        print pending_repo ":" tag
        pending_repo = ""
      }
      # Reset pending_repo if we hit another section (non-image key at same/lower indent)
      /^\s*[a-z]/ && !/^\s*(repository|tag|pullPolicy|digest|registry):/ && pending_repo != "" {
        pending_repo = ""
      }
    ' >> "$IMAGES_FILE"
  done <<< "$PACKAGES"
  echo "" >&2
  echo "  Processed $COUNT BigBang packages" >&2
else
  echo "ERROR: missing BigBang chart/values.yaml; manifest not updated" >&2
  exit 1
fi

###############################################################################
# 3. Non-BigBang Helm chart images (Keda, External-Secrets, Cilium, etc.)
###############################################################################
echo "[3/5] Extracting images from non-BigBang Helm charts..." >&2

# Map of quartz values key → helm repo alias, chart name
# Format: "repoAlias repoURL chartName version"
HELM_CHARTS=()
while IFS= read -r line; do
  [[ -n "$line" ]] && HELM_CHARTS+=("$line")
done < <(yq -r '
  to_entries[] |
  select(.value | type == "!!map") |
  select((.value.enabled // true) == true) |
  select(.value | has("helm")) |
  select(.value.helm | has("repo")) |
  select(.value.helm | has("version")) |
  select(.value.helm.repo | test("repo1\\.dso\\.mil|^$") | not) |
  [.key, .value.helm.repo, .value.helm.version] | @tsv
' "$QUARTZ_VALUES_PATH" 2>/dev/null || true)

# Also check nested helm specs (e.g. kafka.operator.helm) - handled by explicit additions below

# Chart name mapping (quartz values key → actual chart name in repo)
declare -A CHART_NAME_MAP=(
  [certManager]="cert-manager"
  [externalDns]="external-dns"
  [externalSecrets]="external-secrets"
  [k8sgpt]="k8sgpt-operator"
  [nvidiaDevicePlugin]="nvidia-device-plugin"
  [agentgatewayCrds]="agentgateway-crds"
  [kagentCrds]="kagent-crds"
  [openWebui]="open-webui"
  [argoWorkflows]="argo-workflows"
  [argoRollouts]="argo-rollouts"
  [argoEvents]="argo-events"
)

# Manually add Argo sub-charts (repo is at parent level, version at child)
ARGO_REPO=$(yq -r '.argo.helm.repo // ""' "$QUARTZ_VALUES_PATH" 2>/dev/null)
if [[ -n "$ARGO_REPO" ]]; then
  for sub in workflows events rollouts; do
    enabled=$(yq -r ".argo.${sub}.enabled // false" "$QUARTZ_VALUES_PATH" 2>/dev/null)
    ver=$(yq -r ".argo.${sub}.helm.version // \"\"" "$QUARTZ_VALUES_PATH" 2>/dev/null)
    if [[ "$enabled" == "true" && -n "$ver" ]]; then
      HELM_CHARTS+=("argo${sub^}"$'\t'"${ARGO_REPO}"$'\t'"${ver}")
    fi
  done
fi

# Manually add Strimzi (nested under kafka.operator)
STRIMZI_REPO=$(yq -r '.kafka.operator.helm.repo // ""' "$QUARTZ_VALUES_PATH" 2>/dev/null)
STRIMZI_VER=$(yq -r '.kafka.operator.helm.version // ""' "$QUARTZ_VALUES_PATH" 2>/dev/null)
if [[ -n "$STRIMZI_REPO" && -n "$STRIMZI_VER" ]]; then
  HELM_CHARTS+=("strimzi-kafka-operator"$'\t'"${STRIMZI_REPO}"$'\t'"${STRIMZI_VER}")
fi

HELM_CHART_COUNT=0
HTTP_REPO_COUNT=0
declare -A SEEN_HTTP_REPOS=()

# Add/update traditional Helm repositories before we start pulling from them.
for entry in "${HELM_CHARTS[@]}"; do
  IFS=$'\t' read -r key repo_url version <<< "$entry"
  [[ -z "$repo_url" || -z "$version" ]] && continue
  [[ "$repo_url" == oci://* ]] && continue

  repo_alias=$(echo "$key" | tr '[:upper:]' '[:lower:]' | tr -d '-')
  if [[ -z "${SEEN_HTTP_REPOS[$repo_alias]:-}" ]]; then
    helm repo add "$repo_alias" "$repo_url" >/dev/null 2>&1 || true
    SEEN_HTTP_REPOS["$repo_alias"]=1
    HTTP_REPO_COUNT=$((HTTP_REPO_COUNT + 1))
  fi
done

if [[ $HTTP_REPO_COUNT -gt 0 ]]; then
  helm repo update >/dev/null 2>&1 || true
fi

for entry in "${HELM_CHARTS[@]}"; do
  IFS=$'\t' read -r key repo_url version <<< "$entry"
  [[ -z "$repo_url" || -z "$version" ]] && continue

  # Resolve chart name
  chart_name="${CHART_NAME_MAP[$key]:-$key}"
  chart_ref=""

  if [[ "$repo_url" == oci://* ]]; then
    chart_ref="${repo_url}/${chart_name}"
  else
    repo_alias=$(echo "$key" | tr '[:upper:]' '[:lower:]' | tr -d '-')
    chart_ref="${repo_alias}/${chart_name}"
  fi

  # Fetch chart metadata first. Some CRD/helper charts ship no values at all,
  # which should not be treated as a hard extraction failure.
  CHART_METADATA=$(helm show chart "$chart_ref" --version "$version" 2>/dev/null || echo "")
  APP_VERSION=$(printf '%s' "$CHART_METADATA" | yq -r '.appVersion // ""' 2>/dev/null || echo "")
  if [[ -z "$CHART_METADATA" ]]; then
    echo "  WARN: Could not pull values for $chart_name:$version from $repo_url" >&2
    continue
  fi

  CHART_VALUES=$(helm show values "$chart_ref" --version "$version" 2>/dev/null || true)
  if [[ -z "$CHART_VALUES" ]]; then
    HELM_CHART_COUNT=$((HELM_CHART_COUNT + 1))
    continue
  fi

  # Extract images using multiple patterns:
  # Pattern A: registry + repository + tag (e.g. Keda)
  # Pattern B: repository + tag (full path like docker.io/org/image)
  # Pattern C: image: "full-reference:tag"
  echo "$CHART_VALUES" | awk -v appver="$APP_VERSION" '
    /^\s*registry:/ {
      registry = $2; gsub(/["'"'"']/, "", registry)
      name = ""
    }
    /^\s*repository:/ {
      repo = $2; gsub(/["'"'"']/, "", repo)
      name = ""
      if (repo == "" || repo ~ /^#/) { repo = ""; next }
    }
    /^\s*name:/ && repo != "" {
      name = $2; gsub(/["'"'"']/, "", name)
    }
    /^\s*tag:/ {
      tag = $2; gsub(/["'"'"']/, "", tag)
      if (tag == "" || tag == "null" || tag == "~" || tag ~ /^#/) {
        tag = appver
        # These charts add v to appVersion in their image helper.
        if (tag != "" && (repo == "registry.k8s.io/external-dns/external-dns" ||
             repo == "nvcr.io/nvidia/k8s-device-plugin") && tag !~ /^v/) tag = "v" tag
      }
      if (tag == "" || tag ~ /^#/) next
      if (repo == "") next
      if (name != "" && name != "null" && name != "~") repo = repo "/" name
      # Build full image reference
      if (repo ~ /^[a-z]+\.(io|com|aws|dev|k8s\.io)\//) {
        # repo already has full registry prefix (e.g. registry.k8s.io/foo)
        print repo ":" tag
      } else if (registry != "") {
        print registry "/" repo ":" tag
      } else if (repo ~ /^[a-z][a-z0-9-]*\/[a-z]/) {
        # Docker Hub short name (org/image) - prefix with docker.io
        print "docker.io/" repo ":" tag
      }
      registry = ""; repo = ""; name = ""
    }
    /^\s*image:/ {
      img = $2; gsub(/["'"'"']/, "", img)
      if (img ~ /\// && img ~ /:/) print img
    }
  ' >> "$IMAGES_FILE"

  HELM_CHART_COUNT=$((HELM_CHART_COUNT + 1))
done
echo "  Processed $HELM_CHART_COUNT upstream Helm charts" >&2

###############################################################################
# 4. Quartz-specific images (from chart/values.yaml)
###############################################################################
echo "[4/6] Extracting Quartz-specific images from values.yaml..." >&2

# Pattern 1: Full image references (registry/path:tag format in _image keys)
grep -oP '(?:buildah_image|build_tools_image|maven_image|nodejs_image|cypress_image|playwright_image):\s*\K\S+' \
  "$QUARTZ_VALUES_PATH" 2>/dev/null | tr -d '"'"'" | grep "/" >> "$IMAGES_FILE" || true

# Pattern 2: Any string value that looks like a full image reference
AUX_IMAGES_FROM_VALUES=$(yq -r '
  .. | select(type == "!!str") | select(test("^(docker\\.io|quay\\.io|ghcr\\.io|gcr\\.io|public\\.ecr\\.aws|registry\\.k8s\\.io|registry1\\.dso\\.mil|cr\\.kagent\\.dev|cr\\.agentgateway\\.dev|nvcr\\.io)/.*:"))
' "$QUARTZ_VALUES_PATH" 2>/dev/null || true)
if [[ -n "$AUX_IMAGES_FROM_VALUES" ]]; then
  echo "$AUX_IMAGES_FROM_VALUES" >> "$IMAGES_FILE"
fi

echo "  Extracted quartz images from values" >&2

###############################################################################
# 5. Literal images in Quartz templates and Jenkins pod templates
###############################################################################
echo "[5/6] Extracting literal images from Quartz templates..." >&2

QUARTZ_CHART_ROOT="$(cd "$(dirname "$QUARTZ_VALUES_PATH")" && pwd)"
QUARTZ_REPO_ROOT="$(cd "${QUARTZ_CHART_ROOT}/.." && pwd)"
IMAGE_SCAN_PATHS=(
  "$QUARTZ_VALUES_PATH"
  "$QUARTZ_CHART_ROOT/templates"
  "$QUARTZ_CHART_ROOT/files/jenkins"
)

if command -v rg >/dev/null 2>&1; then
  rg -o --no-filename \
    '(docker\.io|quay\.io|ghcr\.io|gcr\.io|public\.ecr\.aws|registry\.k8s\.io|registry1\.dso\.mil|cr\.kagent\.dev|cr\.agentgateway\.dev|nvcr\.io)/[A-Za-z0-9._/@-]+:[A-Za-z0-9._+~-]+' \
    "${IMAGE_SCAN_PATHS[@]}" 2>/dev/null | sort -u >> "$IMAGES_FILE" || true
fi

echo "  Scanned literal image references under ${QUARTZ_REPO_ROOT}" >&2

###############################################################################
# 6. Additional known images (operator-managed, not in chart defaults)
###############################################################################
echo "[6/6] Adding known auxiliary images..." >&2

# Images deployed by operators/CRDs that aren't in Helm chart values
# These are discovered once from a running cluster and maintained here
KNOWN_OPERATOR_IMAGES=(
  # Kaniko (used by Jenkins pipelines, not in any chart values)
  "gcr.io/kaniko-project/executor:v1.24.0-debug"
  # Quartz Terraform-managed runtime images whose repositories are selected
  # outside Helm chart values.
  "public.ecr.aws/karpenter/controller:1.15.1"
  # Baseline repositories can advance these pins before framework main merges.
  "ghcr.io/metrostar/quartz-pkgs/build-tools@sha256:a38bcf9595dc06241a9a2c480b0c27eb3fb8219c923cd9160c9a22a3b0e33894"
  "ghcr.io/metrostar/quartz-pkgs/quartz-evaluator:source-38e584e3fd6a-r4"
  "ghcr.io/metrostar/quartz-pkgs/quartz-evaluator:source-38e584e3fd6a-r5"
  "ghcr.io/metrostar/quartz-pkgs/quartz-evaluator:source-38e584e3fd6a-r6"
  "registry1.dso.mil/ironbank/opensource/ollama/ollama:0.40.12"
  "docker.io/jenkins/inbound-agent:3355.v388858a_47b_33-22-jdk21"
  "ghcr.io/k8sgpt-ai/k8sgpt:v0.4.33"
  "quay.io/argoprojlabs/argocd-image-updater:v1.2.1"
  "ghcr.io/kedacore/keda-admission-webhooks:2.21.0"
  "ghcr.io/kedacore/keda-metrics-apiserver:2.21.0"
  "ghcr.io/kedacore/keda:2.21.0"
  "registry1.dso.mil/ironbank/jetstack/cert-manager-controller:v1.20.2"
  "registry1.dso.mil/ironbank/jetstack/cert-manager-webhook:v1.20.2"
  "registry1.dso.mil/ironbank/jetstack/cert-manager-cainjector:v1.20.2"
  "ghcr.io/jetstack/cert-manager-startupapicheck:v1.20.2"
  "registry.k8s.io/dns/k8s-dns-node-cache:1.26.7"
  "nvcr.io/nvidia/k8s-device-plugin:v0.17.1"
  "quay.io/strimzi/operator:1.0.0"
  "registry1.dso.mil/ironbank/opensource/ollama/ollama:0.30.6"
  "registry1.dso.mil/ironbank/external-dns:v0.21.0-5530815"
  "registry1.dso.mil/ironbank/opensource/istio/pilot:1.29.2"
  "registry1.dso.mil/ironbank/opensource/istio/proxyv2:1.29.2"
  "registry1.dso.mil/ironbank/opensource/istio/install-cni:1.29.2"
  "registry1.dso.mil/ironbank/opensource/istio/ztunnel:1.29.1"
  "registry1.dso.mil/ironbank/opensource/redis/redis8-slim:8.6.2"
  "registry1.dso.mil/ironbank/bitnami/analytics/redis-exporter:v1.84.0"
  "ghcr.io/kagent-dev/kagent/controller:0.9.4"
  "ghcr.io/kagent-dev/kagent/ui:0.9.4"
  "docker.io/grafana/mcp-grafana:0.14.0"
  "docker.io/library/postgres:18.3-alpine"
  "docker.io/library/redis:7.4.2-alpine3.21"
  "registry1.dso.mil/ironbank/neuvector/neuvector/controller:5.5.2"
  "registry1.dso.mil/ironbank/neuvector/neuvector/enforcer:5.5.2"
  "registry1.dso.mil/ironbank/neuvector/neuvector/manager:5.5.2"
  "registry1.dso.mil/ironbank/opensource/prometheus/jmx-exporter:1.0.1"
  "registry1.dso.mil/ironbank/opensource/kiali/kiali-operator:v2.27.0"
  "registry1.dso.mil/ironbank/opensource/kiali/kiali:v2.27.0"
  "cr.agentgateway.dev/controller:v1.2.1"
  # Baseline application CI pod images. ImageSwap rewrites a short Docker Hub
  # name such as postgres:17-alpine to <mirror>/postgres, not
  # <mirror>/library/postgres, so list each one as its pipelines reference it.
  # Digest-pinned sources are mirrored verbatim to keep the pin resolvable.
  "docker.io/sonarsource/sonar-scanner-cli:12.4.0.4321_8.4.0@sha256:6e6eca4d552695a98fb7dab84f0c1bd0885ebbfe272654d1552e24bd7f452d51"
  "docker.io/owasp/dependency-check:13.0.0@sha256:0e8f69ad5b00d62000937f4e57189812343f6903d9c83ee712012d51542a020a"
  "docker.io/postgres:17-alpine@sha256:b0f9560a2de083e2cc7382e75f808c7381a32852a7ec49117deedb300e552b24"
  "docker.io/node:24.18.0-bookworm-slim"
  "docker.io/apache/kafka:4.1.2@sha256:5cc2a2fd93fa2687b44015eee04fb2c3edd9e526bd64bf8bec5ff1e268772e0e"
  "docker.io/maven:3.9.11-eclipse-temurin-21@sha256:6fdc855a6ed81d288ca7ca37ac6ff5e9308b612485c0801d70b25a858c83d237"
  # Baseline infrastructure chart images that framework main does not declare:
  # the Testcontainers Jenkins agent, the operations probe, and the Velero AWS
  # plugin. They are short Docker Hub names, so list them as written.
  "docker.io/docker:28.5.2-dind"
  "docker.io/prom/blackbox-exporter:v0.27.0"
  "docker.io/velero/velero-plugin-for-aws:v1.13.1"
  # The baseline pins Agent Gateway 1.7.0 for Bedrock reasoning responses. The
  # chart sets the controller image; the controller launches the ai-gateway
  # proxy from cr.agentgateway.dev/agentgateway at its own version, which
  # ImageSwap rewrites in the labelled agentgateway namespace.
  "cr.agentgateway.dev/controller:v1.7.0"
  "cr.agentgateway.dev/agentgateway:v1.7.0"
  # The baseline overrides the Big Bang keycloak package (7.2.0-bb.1, Keycloak
  # 26.6.2) to the Iron Bank 26.7.2 build for its security fixes. Big Bang
  # still declares 26.6.2, so list the override until Big Bang ships 26.7.2.
  "registry1.dso.mil/ironbank/opensource/keycloak/keycloak:26.7.2"
)

for img in "${KNOWN_OPERATOR_IMAGES[@]}"; do
  echo "$img" >> "$IMAGES_FILE"
done

###############################################################################
# Build the manifest
###############################################################################
echo "" >&2
echo "=== Building manifest ===" >&2

# Deduplicate and sort, filter out empty lines and localhost refs
FINAL_IMAGES=$(sort -u "$IMAGES_FILE" | grep -v "^$\|^localhost" | grep ":" || true)

# Keep legacy Big Bang image aliases mapped to their actual publishing registries.
normalize_image_source() {
  local image="$1"

  case "$image" in
    registry1.dso.mil/analytics/redis-exporter:*)
      printf 'registry1.dso.mil/ironbank/bitnami/analytics/redis-exporter%s\n' "${image#registry1.dso.mil/analytics/redis-exporter}"
      ;;
    registry1.dso.mil/bitnami/mysql8:*)
      printf 'registry1.dso.mil/ironbank/bitnami/mysql8%s\n' "${image#registry1.dso.mil/bitnami/mysql8}"
      ;;
    registry1.dso.mil/goharbor/harbor-db:*|registry1.dso.mil/goharbor/redis-photon:*)
      printf 'docker.io/goharbor/%s\n' "${image#registry1.dso.mil/goharbor/}"
      ;;
    registry1.dso.mil/neuvector/compliance-config:*)
      printf '%s\n' 'docker.io/rancher/neuvector-compliance-config:1.0.17'
      ;;
    registry1.dso.mil/opensource/postgres/postgresql:*)
      printf 'registry1.dso.mil/ironbank/opensource/postgres/postgresql%s\n' "${image#registry1.dso.mil/opensource/postgres/postgresql}"
      ;;
    registry1.dso.mil/redis:*)
      printf 'registry1.dso.mil/ironbank/opensource/redis/redis8-slim%s\n' "${image#registry1.dso.mil/redis}"
      ;;
    ghcr.io/kagent-dev/kagent:v0.9.4)
      printf '%s\n' 'ghcr.io/kagent-dev/kagent/controller:0.9.4'
      ;;
    *)
      printf '%s\n' "$image"
      ;;
  esac
}

FINAL_IMAGES=$(while IFS= read -r image; do
  [[ -n "$image" ]] || continue
  normalize_image_source "$image"
done <<< "$FINAL_IMAGES" | sort -u)
IMAGE_COUNT=$(echo "$FINAL_IMAGES" | grep -c "." || echo 0)

# Build JSON array preserving clobber flags from existing manifest
JSON=$(echo "$FINAL_IMAGES" | jq -R -s -c --argjson existing "$EXISTING_MANIFEST" '
  split("\n") | map(select(length > 0)) | unique |
  map(. as $img |
    ($img | split(":")[0:-1] | join(":")) as $base |
    ($existing | map(select(.source | startswith($base))) | sort_by(.source) | reverse | .[0].clobber // false) as $clobber |
    { source: $img, clobber: $clobber }
  )
')

# Write formatted output
echo "$JSON" | jq '.' > "$OUTPUT_PATH"

FINAL_COUNT=$(jq '. | length' "$OUTPUT_PATH")
echo "Updated ${OUTPUT_PATH} with ${FINAL_COUNT} images" >&2
echo "" >&2

# Show diff summary if existing manifest was present
if [[ "$EXISTING_MANIFEST" != "[]" ]]; then
  EXISTING_SOURCES=$(echo "$EXISTING_MANIFEST" | jq -r '.[].source' | sort)
  NEW_SOURCES=$(jq -r '.[].source' "$OUTPUT_PATH" | sort)

  ADDED=$(comm -13 <(echo "$EXISTING_SOURCES") <(echo "$NEW_SOURCES") | wc -l)
  REMOVED=$(comm -23 <(echo "$EXISTING_SOURCES") <(echo "$NEW_SOURCES") | wc -l)

  if [[ $ADDED -gt 0 || $REMOVED -gt 0 ]]; then
    echo "Changes: +${ADDED} added, -${REMOVED} removed" >&2
    if [[ $ADDED -gt 0 ]]; then
      echo "  Added:" >&2
      comm -13 <(echo "$EXISTING_SOURCES") <(echo "$NEW_SOURCES") | head -10 | sed 's/^/    /' >&2
      if [[ $ADDED -gt 10 ]]; then
        echo "    ... and $((ADDED - 10)) more" >&2
      fi
    fi
    if [[ $REMOVED -gt 0 ]]; then
      echo "  Removed:" >&2
      comm -23 <(echo "$EXISTING_SOURCES") <(echo "$NEW_SOURCES") | head -10 | sed 's/^/    /' >&2
      if [[ $REMOVED -gt 10 ]]; then
        echo "    ... and $((REMOVED - 10)) more" >&2
      fi
    fi
  else
    echo "No changes detected." >&2
  fi
fi

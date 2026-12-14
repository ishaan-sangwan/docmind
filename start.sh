#!/usr/bin/env bash
# Start SeaweedFS (master + volume + filer + S3 gateway) and the DocMind API.
#
# Usage: ./start.sh [--reload]
#
# Env overrides:
#   SEAWEED_DIR   data directory for SeaweedFS   (default: ./.seaweedfs)
#   S3_PORT       S3 gateway port                (default: port from S3STORAGEURL, else 8333)
#   FILER_PORT    SeaweedFS filer port           (default: 8889)
#   APP_HOST      uvicorn host                   (default: 127.0.0.1)
#   APP_PORT      uvicorn port                   (default: 8000)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

# --- Load .env -------------------------------------------------------------
if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

SEAWEED_DIR="${SEAWEED_DIR:-$ROOT_DIR/.seaweedfs}"
S3_URL="${S3STORAGEURL:-http://localhost:8333}"
S3_PORT="${S3_PORT:-$(sed -nE 's#.*:([0-9]+)/?$#\1#p' <<<"$S3_URL")}"
S3_PORT="${S3_PORT:-8333}"
S3_BUCKET="${S3_BUCKET:-rag-store}"
APP_HOST="${APP_HOST:-127.0.0.1}"
APP_PORT="${APP_PORT:-8000}"
MASTER_PORT="${MASTER_PORT:-9333}"
FILER_PORT="${FILER_PORT:-8889}"

UVICORN_ARGS=()
[[ "${1:-}" == "--reload" ]] && UVICORN_ARGS+=(--reload)

command -v weed >/dev/null || { echo "error: 'weed' (SeaweedFS) not found in PATH" >&2; exit 1; }
command -v uv   >/dev/null || { echo "error: 'uv' not found in PATH" >&2; exit 1; }

mkdir -p "$SEAWEED_DIR/data"
WEED_LOG="$SEAWEED_DIR/weed.log"

# --- S3 identity (so presigned URLs signed with .env keys are accepted) ----
S3_CONFIG_ARGS=()
if [[ -n "${AWS_ACCESS_KEY_ID:-}" && -n "${AWS_SECRET_ACCESS_KEY:-}" ]]; then
  S3_CONFIG="$SEAWEED_DIR/s3.json"
  umask 077
  cat >"$S3_CONFIG" <<EOF
{
  "identities": [
    {
      "name": "docmind",
      "credentials": [
        { "accessKey": "${AWS_ACCESS_KEY_ID}", "secretKey": "${AWS_SECRET_ACCESS_KEY}" }
      ],
      "actions": ["Admin", "Read", "List", "Tagging", "Write"]
    }
  ]
}
EOF
  umask 022
  S3_CONFIG_ARGS+=(-s3.config="$S3_CONFIG")
fi

# --- Cleanup on exit -------------------------------------------------------
WEED_PID=""
cleanup() {
  if [[ -n "$WEED_PID" ]] && kill -0 "$WEED_PID" 2>/dev/null; then
    echo "==> Stopping SeaweedFS (pid $WEED_PID)"
    kill "$WEED_PID" 2>/dev/null || true
    for _ in $(seq 1 10); do
      kill -0 "$WEED_PID" 2>/dev/null || break
      sleep 1
    done
    kill -9 "$WEED_PID" 2>/dev/null || true
    wait "$WEED_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

# --- Start SeaweedFS -------------------------------------------------------
if curl -s -o /dev/null "http://127.0.0.1:${S3_PORT}"; then
  echo "==> SeaweedFS S3 already listening on :${S3_PORT}, reusing it"
else
  echo "==> Starting SeaweedFS (S3 on :${S3_PORT}, logs: $WEED_LOG)"
  weed server \
    -ip=127.0.0.1 \
    -ip.bind=127.0.0.1 \
    -dir="$SEAWEED_DIR/data" \
    -master.port="$MASTER_PORT" \
    -master.volumeSizeLimitMB=1024 \
    -volume.max=0 \
    -filer.port="$FILER_PORT" \
    -s3 \
    -s3.port="$S3_PORT" \
    "${S3_CONFIG_ARGS[@]}" \
    >"$WEED_LOG" 2>&1 &
  WEED_PID=$!

  printf "==> Waiting for S3 gateway"
  for _ in $(seq 1 60); do
    if ! kill -0 "$WEED_PID" 2>/dev/null; then
      echo; echo "error: SeaweedFS exited early, see $WEED_LOG" >&2; tail -n 20 "$WEED_LOG" >&2; exit 1
    fi
    curl -s -o /dev/null "http://127.0.0.1:${S3_PORT}" && break
    printf "."; sleep 1
  done
  echo
  curl -s -o /dev/null "http://127.0.0.1:${S3_PORT}" || { echo "error: S3 gateway did not come up" >&2; exit 1; }
fi

# --- Ensure bucket exists --------------------------------------------------
echo "==> Ensuring bucket '${S3_BUCKET}' exists"
if ! echo "s3.bucket.list" | weed shell -master="127.0.0.1:${MASTER_PORT}" 2>/dev/null | grep -qw -- "${S3_BUCKET}"; then
  echo "s3.bucket.create -name ${S3_BUCKET}" | weed shell -master="127.0.0.1:${MASTER_PORT}" >/dev/null 2>&1 \
    && echo "    created" || echo "    warning: could not create bucket (create it manually)" >&2
fi
if [[ -n "$WEED_PID" ]]; then
  echo "==> SeaweedFS running, press Ctrl+C to stop"
  wait "$WEED_PID"
fi

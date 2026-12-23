#!/usr/bin/env bash
# Start (or update) the bucket that stores project documents on this host.
# Idempotent; never removes the data volume. Needs DOCUMENTS_BIND (this host's VPN
# address), DOCUMENTS_ACCESS_KEY and DOCUMENTS_SECRET_KEY, the same keys the task
# manager has as DOCUMENT_S3_ACCESS_KEY and DOCUMENT_S3_SECRET_KEY.
set -euo pipefail

: "${DOCUMENTS_BIND:?Set the VPN address of this host}"
: "${DOCUMENTS_ACCESS_KEY:?}" "${DOCUMENTS_SECRET_KEY:?}"
export DOCUMENTS_BIND DOCUMENTS_PORT="${DOCUMENTS_PORT:-9200}"
BUCKET="${DOCUMENTS_BUCKET:-project-documents}"
[[ "$DOCUMENTS_ACCESS_KEY$DOCUMENTS_SECRET_KEY" =~ ^[A-Za-z0-9]+$ ]] || {
  echo "The keys must contain only letters and digits" >&2
  exit 1
}
cd "$(dirname "$0")/.."

# One identity, limited to this bucket: it cannot create or remove buckets.
printf -v DOCUMENTS_IDENTITIES \
  '{"identities":[{"name":"task-manager","credentials":[{"accessKey":"%s","secretKey":"%s"}],"actions":["Read:%s","Write:%s","List:%s","Tagging:%s"]}]}' \
  "$DOCUMENTS_ACCESS_KEY" "$DOCUMENTS_SECRET_KEY" "$BUCKET" "$BUCKET" "$BUCKET" "$BUCKET"
export DOCUMENTS_IDENTITIES

# Runners may have Docker without its Compose plugin; the official CLI image has it.
COMPOSE_FILE_PATH=deploy/documents/compose.yaml
if [[ -z "${DOCUMENTS_COMPOSE_IN_CONTAINER:-}" ]] && docker compose version >/dev/null 2>&1; then
  compose() { docker compose -f "$COMPOSE_FILE_PATH" "$@"; }
else
  compose() {
    docker run --rm -i -v /var/run/docker.sock:/var/run/docker.sock \
      -e DOCUMENTS_BIND -e DOCUMENTS_PORT -e DOCUMENTS_IDENTITIES \
      docker:29-cli docker compose -f - "$@" <"$COMPOSE_FILE_PATH"
  }
fi

echo "==> Starting the bucket"
compose pull --quiet
compose up -d --wait --wait-timeout 120

echo "==> Making sure $BUCKET exists"
shell() { docker exec -i atm-documents weed shell -master=127.0.0.1:9333 2>&1; }
for _ in $(seq 1 30); do
  buckets=$(echo "s3.bucket.list" | shell || true)
  grep -qE "^ +$BUCKET\b" <<<"$buckets" && break
  echo "s3.bucket.create -name $BUCKET" | shell >/dev/null || true
  sleep 2
done
grep -qE "^ +$BUCKET\b" <<<"$buckets" || { echo "$buckets" >&2; exit 1; }

echo "==> Checking it from the VPN address"
# --network host: the runner itself may live in a container with another network.
status() {
  docker run --rm --network host --entrypoint curl "$IMAGE" \
    -s -o /dev/null -m 10 -w '%{http_code}' "http://$DOCUMENTS_BIND:$DOCUMENTS_PORT$1" || true
}
IMAGE=$(compose config --images | grep seaweedfs)
for _ in $(seq 1 20); do
  health=$(status /healthz)
  [[ "$health" == 200 ]] && break
  sleep 2
done
[[ "$health" == 200 ]] || { echo "Not answering: $health" >&2; docker logs --tail 40 atm-documents >&2; exit 1; }
anonymous=$(status "/$BUCKET")
[[ "$anonymous" == 403 ]] || { echo "Anonymous access answered $anonymous" >&2; exit 1; }
echo "Document storage OK on $DOCUMENTS_BIND:$DOCUMENTS_PORT ($BUCKET)"

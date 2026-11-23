#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Captures the Scala catalog-service's contract artifacts on the laptop (gluon all-Rust
# Stage A, catalog RED track), as contracts/cart-service/capture.sh does for cart: docs,
# every route's answers (found, missing, malformed, invalid), the paged list and its
# Redis cache, CORS, readiness with Redis and then Postgres down, the schema, metrics.
# From gluon's root with GITHUB_ACTOR/GITHUB_TOKEN exported, Docker running and ports
# 5432, 6379, 8080, 9090 free.
#   tests/contract/contracts/catalog-service/capture.sh [OUT]
# OUT defaults to tests/contract/contracts/catalog-service/<today>.
set -euo pipefail
GLUON="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
OUT="${1:-$GLUON/tests/contract/contracts/catalog-service/$(date +%Y%m%d)}"
cd "$GLUON/services/catalog-service"
rm -rf "$OUT"; mkdir -p "$OUT/http"
B=http://localhost:8080

{ echo "# Provenance"; echo
  echo "- catalog-service commit: $(git rev-parse HEAD)"
  echo "- dirty: $(git status --porcelain | wc -l | tr -d ' ') files"
  echo "- captured: $(date -u +%Y-%m-%dT%H:%M:%SZ) by tests/contract/contracts/catalog-service/capture.sh"
  echo "- $(java -version 2>&1 | head -1)"; } > "$OUT/PROVENANCE.md"

sbt -batch clean stage < /dev/null
docker compose down -v > /dev/null 2>&1 || true
docker compose up -d --wait
./target/universal/stage/bin/catalog-service > "$OUT/stdout.log" 2>&1 < /dev/null &
SVC=$!
trap 'kill $SVC 2>/dev/null || true; docker compose down -v > /dev/null 2>&1 || true' EXIT
for _ in $(seq 1 90); do curl -sf "$B/health/ready" > /dev/null && break; sleep 1; done

cap() { local name=$1; shift; curl -si "$@" > "$OUT/http/$name.txt"; }
# An outage capture: Scala may not answer at all (curl 28 after -m), which is recorded.
cap_down() {
  local name=$1; shift
  curl -si -m 20 "$@" > "$OUT/http/$name.txt" || echo "(no answer: curl exit $?)" >> "$OUT/http/$name.txt"
}
J='Content-Type: application/json'
id_of() { sed -n 's/.*"id":"\([^"]*\)".*/\1/p' "$OUT/http/$1.txt" | head -1; }
MISSING=00000000-0000-4000-8000-000000000000
redis() { docker compose exec -T redis redis-cli "$@"; }

curl -s "$B/docs/docs.yaml" > "$OUT/openapi.yaml"
cap docs "$B/docs"
cap docs-slash "$B/docs/"
cap asyncapi-json "$B/docs/asyncapi.json"
cap asyncapi-slash "$B/docs/asyncapi/"
cap health "$B/health"
cap health-ready "$B/health/ready"

cap list-200-empty "$B/catalogs"
cap create-201 -X POST "$B/catalogs" -H "$J" \
  -d '{"name":"Classic Mug","description":"350ml stoneware mug","priceCents":1299,"sku":"SKU-MUG-001"}'
ID="$(id_of create-201)"
cap create-201-second -X POST "$B/catalogs" -H "$J" \
  -d '{"name":"Logo Tee","description":"","priceCents":0,"sku":"SKU-TEE-002"}'
cap create-201-duplicate-sku -X POST "$B/catalogs" -H "$J" \
  -d '{"name":"Mug again","description":"d","priceCents":1,"sku":"SKU-MUG-001"}'
cap create-400-name-blank -X POST "$B/catalogs" -H "$J" -d '{"name":"  ","description":"d","priceCents":1,"sku":"S"}'
cap create-400-price-negative -X POST "$B/catalogs" -H "$J" -d '{"name":"n","description":"d","priceCents":-1,"sku":"S"}'
cap create-400-sku-blank -X POST "$B/catalogs" -H "$J" -d '{"name":"n","description":"d","priceCents":1,"sku":" "}'
cap create-400-body-malformed -X POST "$B/catalogs" -H "$J" -d '{"name":'
cap create-400-body-missing-field -X POST "$B/catalogs" -H "$J" -d '{"name":"n","priceCents":1,"sku":"S"}'
cap get-200 "$B/catalogs/$ID"
cap get-404 "$B/catalogs/$MISSING"
cap get-400-malformed-id "$B/catalogs/not-a-uuid"
cap patch-200 -X PATCH "$B/catalogs/$ID" -H "$J" -d '{"name":"Classic Mug v2","description":"350ml","priceCents":1499}'
cap put-200 -X PUT "$B/catalogs/$ID" -H "$J" -d '{"name":"Classic Mug v3","description":"350ml","priceCents":1599}'
cap patch-400-name-blank -X PATCH "$B/catalogs/$ID" -H "$J" -d '{"name":"","description":"d","priceCents":1}'
cap patch-400-invalid-before-lookup -X PATCH "$B/catalogs/$MISSING" -H "$J" -d '{"name":"","description":"d","priceCents":1}'
cap patch-404 -X PATCH "$B/catalogs/$MISSING" -H "$J" -d '{"name":"n","description":"d","priceCents":1}'
cap put-404 -X PUT "$B/catalogs/$MISSING" -H "$J" -d '{"name":"n","description":"d","priceCents":1}'
cap patch-400-body-missing-field -X PATCH "$B/catalogs/$ID" -H "$J" -d '{"name":"n"}'

redis FLUSHALL > /dev/null
cap list-200 "$B/catalogs"
cap list-200-page "$B/catalogs?limit=1&offset=1"
cap list-200-past-end "$B/catalogs?limit=5&offset=10"
cap list-400-limit-zero "$B/catalogs?limit=0"
cap list-400-limit-101 "$B/catalogs?limit=101"
cap list-400-offset-negative "$B/catalogs?offset=-1"
cap list-400-limit-text "$B/catalogs?limit=lots"
redis --scan --pattern 'catalog-list:*' | sort > "$OUT/redis-keys.txt"
redis TTL catalog-list:20:0 > "$OUT/redis-ttl.txt"
redis GET catalog-list:20:0 > "$OUT/redis-value.txt"
# TTL-only freshness: a write isn't seen in a cached page until it expires.
cap create-201-third -X POST "$B/catalogs" -H "$J" -d '{"name":"Cap","description":"d","priceCents":5,"sku":"SKU-CAP-003"}'
cap list-200-cached-stale "$B/catalogs"
redis DEL catalog-list:20:0 > /dev/null
cap list-200-after-expiry "$B/catalogs"

cap delete-204 -X DELETE "$B/catalogs/$ID"
cap delete-404 -X DELETE "$B/catalogs/$ID"
cap get-404-deleted "$B/catalogs/$ID"
cap unknown-path "$B/nope"
cap method-not-allowed -X POST "$B/catalogs/$ID"
cap cors-preflight -X OPTIONS "$B/catalogs" -H 'Origin: http://localhost:5173' \
  -H 'Access-Control-Request-Method: PATCH' -H 'Access-Control-Request-Headers: Content-Type'
cap cors-simple "$B/catalogs" -H 'Origin: http://localhost:5173'
docker compose exec -T postgres pg_dump -s -U catalog catalog > "$OUT/schema.sql"
curl -s http://localhost:9090/metrics > "$OUT/metrics.txt" || true

docker compose stop redis > /dev/null
cap_down health-ready-redis-down "$B/health/ready"
cap_down list-200-redis-down "$B/catalogs"
docker compose start redis > /dev/null
docker compose stop postgres > /dev/null
cap_down health-ready-postgres-down "$B/health/ready"
cap_down get-500-postgres-down "$B/catalogs/$MISSING"
cap_down health-postgres-down "$B/health"
# Laptop paths out of the JVM's warnings once it has stopped, as the older capture
# scripts do (gluon bin/sandbox-export's CAPTURE_EDITS; its export refuses them).
kill $SVC 2>/dev/null || true
wait $SVC 2>/dev/null || true
sed -i '' -e "s#$GLUON#/Users/<user>/<path-to>/gluon#g" -e "s#$HOME#/Users/<user>#g" "$OUT/stdout.log"
echo "captured: $OUT"

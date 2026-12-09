#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Captures the Scala catalog-service's contract artifacts on the laptop (gluon all-Rust
# Stage A, catalog RED track; ADM-12..18 catch-up), as contracts/cart-service/capture.sh
# does for cart: docs, every route's answers (found, missing, malformed, invalid,
# unauthorized), copy/media, retire and search, the paged list and its
# generation-keyed Redis cache, CORS, readiness with Redis and then Postgres down, the
# schema, metrics.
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

# Writes carry the operator token (ADM-16); reads are open.
T='Authorization: Bearer dev-operator-token'
W=(-H "$J" -H "$T")
IMG='"imageUrl":"https://images.example.com/mug.jpg","imageAlt":"A white mug"'
LONG='"longDescription":"Glazed stoneware.\n\nDishwasher safe."'

cap list-200-empty "$B/catalogs"
cap create-201 -X POST "$B/catalogs" "${W[@]}" \
  -d "{\"name\":\"Classic Mug\",\"description\":\"350ml stoneware mug\",\"priceCents\":1299,\"sku\":\"SKU-MUG-001\",$LONG,$IMG}"
ID="$(id_of create-201)"
cap create-201-second -X POST "$B/catalogs" "${W[@]}" \
  -d '{"name":"Logo Tee","description":"","priceCents":0,"sku":"SKU-TEE-002"}'
ID2="$(id_of create-201-second)"
cap create-409-duplicate-sku -X POST "$B/catalogs" "${W[@]}" \
  -d '{"name":"Mug again","description":"d","priceCents":1,"sku":"SKU-MUG-001"}'
cap create-400-name-blank -X POST "$B/catalogs" "${W[@]}" -d '{"name":"  ","description":"d","priceCents":1,"sku":"S"}'
cap create-400-price-negative -X POST "$B/catalogs" "${W[@]}" -d '{"name":"n","description":"d","priceCents":-1,"sku":"S"}'
cap create-400-sku-blank -X POST "$B/catalogs" "${W[@]}" -d '{"name":"n","description":"d","priceCents":1,"sku":" "}'
cap create-400-body-malformed -X POST "$B/catalogs" "${W[@]}" -d '{"name":'
cap create-400-body-missing-field -X POST "$B/catalogs" "${W[@]}" -d '{"name":"n","priceCents":1,"sku":"S"}'
# Copy/media rules (ADM-12/14), in Scala's check order.
LONG_URL="https://images.example.com/$(printf 'a%.0s' $(seq 1 2030))"
cap create-400-alt-without-url -X POST "$B/catalogs" "${W[@]}" -d '{"name":"n","description":"d","priceCents":1,"sku":"S","imageAlt":"x"}'
cap create-400-url-too-long -X POST "$B/catalogs" "${W[@]}" -d "{\"name\":\"n\",\"description\":\"d\",\"priceCents\":1,\"sku\":\"S\",\"imageUrl\":\"$LONG_URL\",\"imageAlt\":\"x\"}"
cap create-400-url-not-https -X POST "$B/catalogs" "${W[@]}" -d '{"name":"n","description":"d","priceCents":1,"sku":"S","imageUrl":"http://images.example.com/a.jpg","imageAlt":"x"}'
cap create-400-url-relative -X POST "$B/catalogs" "${W[@]}" -d '{"name":"n","description":"d","priceCents":1,"sku":"S","imageUrl":"/a.jpg","imageAlt":"x"}'
cap create-400-url-without-alt -X POST "$B/catalogs" "${W[@]}" -d '{"name":"n","description":"d","priceCents":1,"sku":"S","imageUrl":"https://images.example.com/a.jpg"}'
cap create-400-alt-blank -X POST "$B/catalogs" "${W[@]}" -d '{"name":"n","description":"d","priceCents":1,"sku":"S","imageUrl":"https://images.example.com/a.jpg","imageAlt":"  "}'
cap create-400-alt-too-long -X POST "$B/catalogs" "${W[@]}" -d "{\"name\":\"n\",\"description\":\"d\",\"priceCents\":1,\"sku\":\"S\",\"imageUrl\":\"https://images.example.com/a.jpg\",\"imageAlt\":\"$(printf 'a%.0s' $(seq 1 301))\"}"
# Operator token (ADM-16): 401 before body rules, lookup and conflict.
cap create-401-no-token -X POST "$B/catalogs" -H "$J" -d '{"name":"n","description":"d","priceCents":1,"sku":"SKU-NOTOKEN"}'
cap create-401-wrong-token -X POST "$B/catalogs" -H "$J" -H 'Authorization: Bearer nope' -d '{"name":"n","description":"d","priceCents":1,"sku":"SKU-NOTOKEN"}'
cap create-401-basic-scheme -X POST "$B/catalogs" -H "$J" -H 'Authorization: Basic ZGV2LW9wZXJhdG9yLXRva2Vu' -d '{"name":"n","description":"d","priceCents":1,"sku":"SKU-NOTOKEN"}'
cap create-201-scheme-lowercase -X POST "$B/catalogs" -H "$J" -H 'Authorization: bearer dev-operator-token' -d '{"name":"Lower","description":"d","priceCents":1,"sku":"SKU-LOWER"}'
cap create-401-before-400 -X POST "$B/catalogs" -H "$J" -d '{"name":"  ","description":"d","priceCents":1,"sku":"S"}'
cap create-401-before-409 -X POST "$B/catalogs" -H "$J" -d '{"name":"n","description":"d","priceCents":1,"sku":"SKU-MUG-001"}'
cap create-400-malformed-before-401 -X POST "$B/catalogs" -H "$J" -d '{"name":'
cap patch-401-no-token -X PATCH "$B/catalogs/$ID" -H "$J" -d '{"name":"n","description":"d","priceCents":1}'
cap put-401-no-token -X PUT "$B/catalogs/$ID" -H "$J" -d '{"name":"n","description":"d","priceCents":1}'
cap patch-401-before-404 -X PATCH "$B/catalogs/$MISSING" -H "$J" -d '{"name":"n","description":"d","priceCents":1}'
cap delete-401-no-token -X DELETE "$B/catalogs/$ID"
cap delete-401-before-404 -X DELETE "$B/catalogs/$MISSING"
cap get-200 "$B/catalogs/$ID"
cap get-404 "$B/catalogs/$MISSING"
cap get-400-malformed-id "$B/catalogs/not-a-uuid"
cap patch-200 -X PATCH "$B/catalogs/$ID" "${W[@]}" -d "{\"name\":\"Classic Mug v2\",\"description\":\"350ml\",\"priceCents\":1499,$LONG,$IMG}"
# Full replace: omitted optional fields are cleared; status omitted stays.
cap put-200 -X PUT "$B/catalogs/$ID" "${W[@]}" -d '{"name":"Classic Mug v3","description":"350ml","priceCents":1599}'
cap patch-400-name-blank -X PATCH "$B/catalogs/$ID" "${W[@]}" -d '{"name":"","description":"d","priceCents":1}'
cap patch-400-invalid-before-lookup -X PATCH "$B/catalogs/$MISSING" "${W[@]}" -d '{"name":"","description":"d","priceCents":1}'
cap patch-400-url-without-alt -X PATCH "$B/catalogs/$ID" "${W[@]}" -d '{"name":"n","description":"d","priceCents":1,"imageUrl":"https://images.example.com/a.jpg"}'
cap patch-404 -X PATCH "$B/catalogs/$MISSING" "${W[@]}" -d '{"name":"n","description":"d","priceCents":1}'
cap put-404 -X PUT "$B/catalogs/$MISSING" "${W[@]}" -d '{"name":"n","description":"d","priceCents":1}'
cap patch-400-body-missing-field -X PATCH "$B/catalogs/$ID" "${W[@]}" -d '{"name":"n"}'
# Retire (ADM-15).
cap patch-200-retire -X PATCH "$B/catalogs/$ID2" "${W[@]}" -d '{"name":"Logo Tee","description":"","priceCents":0,"status":"retired"}'
cap patch-200-status-omitted -X PATCH "$B/catalogs/$ID2" "${W[@]}" -d '{"name":"Logo Tee","description":"still retired","priceCents":0}'
cap patch-400-status-unknown -X PATCH "$B/catalogs/$ID2" "${W[@]}" -d '{"name":"Logo Tee","description":"","priceCents":0,"status":"gone"}'
cap patch-400-name-before-status -X PATCH "$B/catalogs/$ID2" "${W[@]}" -d '{"name":"","description":"","priceCents":0,"status":"gone"}'
cap get-200-retired "$B/catalogs/$ID2"

redis FLUSHALL > /dev/null
cap list-200 "$B/catalogs"
cap list-200-page "$B/catalogs?limit=1&offset=1"
cap list-200-past-end "$B/catalogs?limit=5&offset=10"
cap list-200-status-retired "$B/catalogs?status=retired"
cap list-200-status-all "$B/catalogs?status=all"
cap list-400-limit-zero "$B/catalogs?limit=0"
cap list-400-limit-101 "$B/catalogs?limit=101"
cap list-400-offset-negative "$B/catalogs?offset=-1"
cap list-400-limit-text "$B/catalogs?limit=lots"
cap list-400-status-unknown "$B/catalogs?status=gone"
cap list-400-pagination-before-status "$B/catalogs?limit=0&status=gone"
# Search (ADM-18): uncached; ANDed with status.
cap list-200-q "$B/catalogs?q=MUG"
cap list-200-q-sku "$B/catalogs?q=tee-002&status=all"
cap list-200-q-blank "$B/catalogs?q=%20%20"
cap list-200-q-literal-percent "$B/catalogs?q=%25"
cap list-400-q-too-long "$B/catalogs?q=$(printf 'a%.0s' $(seq 1 101))"
cap list-400-status-before-q "$B/catalogs?status=gone&q=$(printf 'a%.0s' $(seq 1 101))"
GEN="$(redis GET catalog-list:gen | tr -d '\r')"; GEN="${GEN:-0}" # missing = 0
redis --scan --pattern 'catalog-list:*' | sort > "$OUT/redis-keys.txt"
echo "$GEN" > "$OUT/redis-gen.txt"
redis TTL "catalog-list:g$GEN:active:20:0" > "$OUT/redis-ttl.txt"
redis GET "catalog-list:g$GEN:active:20:0" > "$OUT/redis-value.txt"
# Every write invalidates (generation INCR): the next list sees it.
cap create-201-third -X POST "$B/catalogs" "${W[@]}" -d '{"name":"Cap","description":"d","priceCents":5,"sku":"SKU-CAP-003"}'
redis GET catalog-list:gen > "$OUT/redis-gen-after-write.txt"
cap list-200-after-write "$B/catalogs"

cap delete-204 -X DELETE "$B/catalogs/$ID" -H "$T"
cap delete-404 -X DELETE "$B/catalogs/$ID" -H "$T"
cap get-404-deleted "$B/catalogs/$ID"
cap unknown-path "$B/nope"
cap method-not-allowed -X POST "$B/catalogs/$ID" -H "$T"
cap cors-preflight -X OPTIONS "$B/catalogs" -H 'Origin: http://localhost:5173' \
  -H 'Access-Control-Request-Method: PATCH' -H 'Access-Control-Request-Headers: Content-Type, Authorization'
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

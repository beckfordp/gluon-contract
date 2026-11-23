#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Captures the Scala cart-service's contract artifacts on the laptop (gluon all-Rust
# Stage A, cart RED track), as contracts/user-service/CAPTURE.md does for user-service:
# docs, every route's answers (found, missing, malformed, over the limit), CORS,
# readiness with Redis down, and the metrics exposition. From gluon's root with
# GITHUB_ACTOR/GITHUB_TOKEN exported, Docker running and ports 6379, 8080, 9090 free.
#   tests/contract/contracts/cart-service/capture.sh [OUT]
# OUT defaults to tests/contract/contracts/cart-service/<today>.
set -euo pipefail
GLUON="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
OUT="${1:-$GLUON/tests/contract/contracts/cart-service/$(date +%Y%m%d)}"
cd "$GLUON/services/cart-service"
rm -rf "$OUT"; mkdir -p "$OUT/http"
B=http://localhost:8080

{ echo "# Provenance"; echo
  echo "- cart-service commit: $(git rev-parse HEAD)"
  echo "- dirty: $(git status --porcelain | wc -l | tr -d ' ') files"
  echo "- captured: $(date -u +%Y-%m-%dT%H:%M:%SZ) by tests/contract/contracts/cart-service/capture.sh"
  echo "- $(java -version 2>&1 | head -1)"; } > "$OUT/PROVENANCE.md"

sbt -batch clean stage < /dev/null
docker compose down -v > /dev/null 2>&1 || true
docker compose up -d --wait
./target/universal/stage/bin/cart-service > "$OUT/stdout.log" 2>&1 < /dev/null &
SVC=$!
trap 'kill $SVC 2>/dev/null || true; docker compose down -v > /dev/null 2>&1 || true' EXIT
for _ in $(seq 1 90); do curl -sf "$B/health/ready" > /dev/null && break; sleep 1; done

cap() { local name=$1; shift; curl -si "$@" > "$OUT/http/$name.txt"; }
J='Content-Type: application/json'
id_of() { sed -n 's/.*"id":"\([^"]*\)".*/\1/p' "$OUT/http/$1.txt"; }

curl -s "$B/docs/docs.yaml" > "$OUT/openapi.yaml"
cap docs "$B/docs"
cap docs-slash "$B/docs/"
cap docs-yaml-headers -I "$B/docs/docs.yaml"
cap asyncapi-json "$B/docs/asyncapi.json"
cap asyncapi-slash "$B/docs/asyncapi/"

cap health "$B/health"
cap health-ready "$B/health/ready"
cap create-201 -X POST "$B/carts"
CART="$(id_of create-201)"
cap get-200-empty "$B/carts/$CART"
cap add-200 -X POST "$B/carts/$CART/items" -H "$J" -d '{"sku":"SKU-MUG-001","quantity":2}'
cap add-200-increment -X POST "$B/carts/$CART/items" -H "$J" -d '{"sku":"SKU-MUG-001","quantity":3}'
cap add-200-second -X POST "$B/carts/$CART/items" -H "$J" -d '{"sku":"SKU-TEE-002","quantity":1}'
cap get-200-items "$B/carts/$CART"
cap add-400-over-limit -X POST "$B/carts/$CART/items" -H "$J" -d '{"sku":"SKU-MUG-001","quantity":995}'
cap add-400-quantity-zero -X POST "$B/carts/$CART/items" -H "$J" -d '{"sku":"SKU-MUG-001","quantity":0}'
cap add-400-quantity-1000 -X POST "$B/carts/$CART/items" -H "$J" -d '{"sku":"SKU-MUG-001","quantity":1000}'
cap add-400-sku-blank -X POST "$B/carts/$CART/items" -H "$J" -d '{"sku":"  ","quantity":1}'
cap add-400-sku-reserved -X POST "$B/carts/$CART/items" -H "$J" -d '{"sku":"__created_at","quantity":1}'
cap add-400-sku-long -X POST "$B/carts/$CART/items" -H "$J" -d "{\"sku\":\"$(printf 'S%.0s' $(seq 1 129))\",\"quantity\":1}"
cap add-400-body-malformed -X POST "$B/carts/$CART/items" -H "$J" -d '{"sku":'
cap add-400-body-missing-field -X POST "$B/carts/$CART/items" -H "$J" -d '{"sku":"SKU-MUG-001"}'
cap add-400-invalid-before-lookup -X POST "$B/carts/00000000-0000-4000-8000-000000000000/items" -H "$J" -d '{"sku":"SKU-MUG-001","quantity":0}'
cap add-404 -X POST "$B/carts/00000000-0000-4000-8000-000000000000/items" -H "$J" -d '{"sku":"SKU-MUG-001","quantity":1}'
cap remove-200 -X DELETE "$B/carts/$CART/items/SKU-TEE-002"
cap remove-200-absent-sku -X DELETE "$B/carts/$CART/items/SKU-NOPE"
cap remove-400-sku-reserved -X DELETE "$B/carts/$CART/items/__updated_at"
cap remove-404 -X DELETE "$B/carts/00000000-0000-4000-8000-000000000000/items/SKU-MUG-001"
cap get-400-malformed-id "$B/carts/not-a-uuid"
cap get-404 "$B/carts/00000000-0000-4000-8000-000000000000"
cap delete-204 -X DELETE "$B/carts/$CART"
cap delete-404 -X DELETE "$B/carts/$CART"
cap get-404-deleted "$B/carts/$CART"
cap unknown-path "$B/nope"
cap method-not-allowed -X PUT "$B/carts/$CART"
cap cors-preflight -X OPTIONS "$B/carts" -H 'Origin: http://localhost:5173' \
  -H 'Access-Control-Request-Method: POST' -H 'Access-Control-Request-Headers: Content-Type'
cap cors-simple -X POST "$B/carts" -H 'Origin: http://localhost:5173'
cap cors-unknown-path "$B/nope" -H 'Origin: http://localhost:5173'
docker compose exec -T redis redis-cli --scan --pattern 'cart:*' > "$OUT/redis-keys.txt"
NEW="$(curl -s -X POST "$B/carts" | sed -n 's/.*"id":"\([^"]*\)".*/\1/p')"
docker compose exec -T redis redis-cli TTL "cart:$NEW" > "$OUT/redis-ttl.txt"
docker compose exec -T redis redis-cli HGETALL "cart:$NEW" > "$OUT/redis-hash.txt"
curl -s http://localhost:9090/metrics > "$OUT/metrics.txt" || true
docker compose stop redis > /dev/null
cap health-ready-redis-down "$B/health/ready"
cap get-500-redis-down -m 20 "$B/carts/$NEW"
cap health-redis-down "$B/health"
# Laptop paths out of the JVM's warnings once it has stopped, as the older capture
# scripts do (gluon bin/sandbox-export's CAPTURE_EDITS; its export refuses them).
kill $SVC 2>/dev/null || true
wait $SVC 2>/dev/null || true
sed -i '' -e "s#$GLUON#/Users/<user>/<path-to>/gluon#g" -e "s#$HOME#/Users/<user>#g" "$OUT/stdout.log"
echo "captured: $OUT"

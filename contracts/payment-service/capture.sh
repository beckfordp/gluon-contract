#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Captures the Scala payment-service's contract artifacts on the laptop (gluon all-Rust
# Stage A, payment RED track), as contracts/inventory-service/capture.sh does for
# inventory: docs, payment methods and their validation, payments CRUD, authorize
# (approved, declined, replayed, conflicting), the outbox rows, the two consumers
# (DispatchConfirmed captures or fails, DispatchFailed and OrderCancelled void, races
# flag reconciliation, dead letters, unrelated types), the operator's expire,
# reconciliations and operator auth, CORS, readiness with Postgres down, the schema.
# Its own compose project (Kafka on host port 19092: gluon-local holds 9092).
# From gluon's root with GITHUB_ACTOR/GITHUB_TOKEN exported, Docker running and ports
# 5432, 19092, 8080, 9090 free.
#   tests/contract/contracts/payment-service/capture.sh [OUT]
# OUT defaults to tests/contract/contracts/payment-service/<today>.
set -euo pipefail
GLUON="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
OUT="${1:-$GLUON/tests/contract/contracts/payment-service/$(date +%Y%m%d)}"
cd "$GLUON/services/payment-service"
rm -rf "$OUT"; mkdir -p "$OUT/http" "$OUT/kafka" "$OUT/db"
B=http://localhost:8080
COMPOSE="$(mktemp -d)/compose.yml"
cat > "$COMPOSE" <<'YML'
name: payment-capture
services:
  postgres:
    image: postgres:16-alpine
    environment: {POSTGRES_DB: payment, POSTGRES_USER: payment, POSTGRES_PASSWORD: payment}
    ports: ["5432:5432"]
    healthcheck: {test: ["CMD-SHELL", "pg_isready -U payment"], interval: 2s, timeout: 5s, retries: 30}
  kafka:
    image: apache/kafka:3.8.0
    ports: ["19092:9092"]
    environment:
      KAFKA_NODE_ID: 1
      KAFKA_PROCESS_ROLES: broker,controller
      KAFKA_LISTENERS: EXTERNAL://:9092,INTERNAL://:29092,CONTROLLER://:9093
      KAFKA_ADVERTISED_LISTENERS: EXTERNAL://localhost:19092,INTERNAL://localhost:29092
      KAFKA_INTER_BROKER_LISTENER_NAME: INTERNAL
      KAFKA_CONTROLLER_LISTENER_NAMES: CONTROLLER
      KAFKA_CONTROLLER_QUORUM_VOTERS: 1@localhost:9093
      KAFKA_LISTENER_SECURITY_PROTOCOL_MAP: CONTROLLER:PLAINTEXT,EXTERNAL:PLAINTEXT,INTERNAL:PLAINTEXT
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
      CLUSTER_ID: MkU3OEVBNTcwNTJENDM2Qk
    healthcheck:
      test: ["CMD-SHELL", "/opt/kafka/bin/kafka-broker-api-versions.sh --bootstrap-server localhost:29092"]
      interval: 5s
      timeout: 10s
      retries: 30
YML
dc() { docker compose -f "$COMPOSE" "$@"; }

{ echo "# Provenance"; echo
  echo "- payment-service commit: $(git rev-parse HEAD)"
  echo "- dirty: $(git status --porcelain | wc -l | tr -d ' ') files"
  echo "- captured: $(date -u +%Y-%m-%dT%H:%M:%SZ) by tests/contract/contracts/payment-service/capture.sh"
  echo "- $(java -version 2>&1 | head -1)"; } > "$OUT/PROVENANCE.md"

# compile first: a cold `stage` can run asyncApiGenerateSpec before the classes exist.
sbt -batch clean compile stage < /dev/null
dc down -v > /dev/null 2>&1 || true
dc up -d --wait
kbin() { local tool=$1; shift; dc exec -T kafka "/opt/kafka/bin/$tool.sh" --bootstrap-server localhost:29092 "$@"; }
for t in order-events fulfilment-events order-events-dlq fulfilment-events-dlq; do
  kbin kafka-topics --create --if-not-exists --topic "$t" --partitions 1 --replication-factor 1 > /dev/null
done
KAFKA_BOOTSTRAP_SERVERS=localhost:19092 ./target/universal/stage/bin/payment-service \
  > "$OUT/stdout.log" 2>&1 < /dev/null &
SVC=$!
trap 'kill $SVC 2>/dev/null || true; dc down -v > /dev/null 2>&1 || true' EXIT
for _ in $(seq 1 90); do curl -sf "$B/health/ready" > /dev/null && break; sleep 1; done

cap() { local name=$1; shift; curl -si "$@" > "$OUT/http/$name.txt"; }
cap_down() {
  local name=$1; shift
  curl -si -m 20 "$@" > "$OUT/http/$name.txt" || echo "(no answer: curl exit $?)" >> "$OUT/http/$name.txt"
}
J='Content-Type: application/json'
id_of() { sed -n 's/.*"id":"\([^"]*\)".*/\1/p' "$OUT/http/$1.txt" | head -1; }
MISSING=00000000-0000-4000-8000-000000000000
o() { printf "00000000-0000-4000-8000-0000000000%02d" "$1"; }   # order ids
psql() { dc exec -T postgres psql -U payment payment -At "$@"; }
# One record, key TAB value, as its envelope (`produce TOPIC KEY VALUE`).
produce() {
  printf '%s\t%s\n' "$2" "$3" | kbin kafka-console-producer --topic "$1" \
    --property parse.key=true --property key.separator=$'\t' > /dev/null
}
envelope() {  # envelope N TYPE PAYLOAD
  printf '{"eventId":"e0000000-0000-4000-8000-0000000000%02d","eventType":"%s","timestamp":"2026-11-22T10:00:00Z","source":"capture","correlationId":"c-%s","payload":%s}' "$1" "$2" "$1" "$3"
}

cancelled() { envelope "$1" OrderCancelled "{\"orderId\":\"$2\",\"customerId\":\"7c9e6679-7425-40de-944b-e07fc1f90ae7\",\"timestamp\":\"2026-11-22T10:00:00Z\",\"reason\":\"customer\"}"; }
ITEMS='[{"sku":"SKU-A","productName":"Cup","quantity":1,"unitPriceCents":4999}]'
dispatched() { envelope "$1" DispatchConfirmed "{\"orderId\":\"$2\",\"trackingNo\":\"TRK-$1\",\"items\":$ITEMS}"; }
failed() { envelope "$1" DispatchFailed "{\"orderId\":\"$2\",\"reason\":\"carrier_unavailable\"}"; }
payments() { psql -c "SELECT order_id, amount_cents, status, auth_id IS NOT NULL, expires_at IS NOT NULL, decline_reason FROM payment ORDER BY order_id"; }
outbox() { psql -c "SELECT aggregate_id, correlation_id, payload->>'eventType', payload->>'source', payload->'payload' FROM outbox_events ORDER BY created_at, aggregate_id"; }
settle() { sleep 4; }

curl -s "$B/docs/docs.yaml" > "$OUT/openapi.yaml"
cap docs "$B/docs"
cap docs-slash "$B/docs/"
cap asyncapi-json "$B/docs/asyncapi.json"
cap asyncapi-slash "$B/docs/asyncapi/"
cap health "$B/health"
cap health-ready "$B/health/ready"

# Payment methods. 4242: approves; 0002: declines authorize; 4444: declines capture.
M="$B/payments/methods"
ADDR='{"line1":"1 High Street","line2":"Flat 2","city":"London","postalCode":"SW1A 1AA","country":"GB"}'
CUST=c1f2a3b4-5d6e-4f70-8a9b-0c1d2e3f4a5b
method() { local name=$1 card=$2 expiry=${3:-12/99} addr=${4:-$ADDR} cust=${5:-$CUST}; cap "$name" -X POST "$M" -H "$J" -d "{\"customerId\":\"$cust\",\"cardNumber\":\"$card\",\"expiry\":\"$expiry\",\"billingAddress\":$addr}"; }
method method-201-visa "4242 4242 4242 4242"
OK="$(id_of method-201-visa)"
method method-201-decline 4000000000000002
DECLINE="$(id_of method-201-decline)"
method method-201-mastercard-capture-decline 5555555555554444
CAPDECLINE="$(id_of method-201-mastercard-capture-decline)"
method method-201-amex 378282246310005
method method-201-other 6011111111111117
method method-400-luhn 4242424242424241
method method-400-short 424242
method method-400-letters 4242abcd42424242
method method-400-expiry-format 4242424242424242 1299
method method-400-expiry-month 4242424242424242 13/99
method method-400-expired 4242424242424242 01/20
method method-400-customer-blank 4242424242424242 12/99 "$ADDR" " "
method method-400-line1 4242424242424242 12/99 '{"line1":" ","city":"London","postalCode":"SW1A 1AA","country":"GB"}'
method method-400-city 4242424242424242 12/99 '{"line1":"1","city":"","postalCode":"SW1A 1AA","country":"GB"}'
method method-400-postal 4242424242424242 12/99 '{"line1":"1","city":"London","postalCode":" ","country":"GB"}'
method method-400-country 4242424242424242 12/99 '{"line1":"1","city":"London","postalCode":"SW1A 1AA","country":"gb"}'
method method-201-no-line2 4242424242424242 12/99 '{"line1":"1","city":"London","postalCode":"SW1A 1AA","country":"GB"}'
cap method-400-body-malformed -X POST "$M" -H "$J" -d '{"customerId":'
psql -c "SELECT customer_id, card_token, last4, brand, expiry, billing_address FROM payment_methods ORDER BY created_at" > "$OUT/db/payment-methods.txt"

# Payments CRUD.
P="$B/payments"
cap create-201 -X POST "$P" -H "$J" -d '{"orderId":"order-crud-1","amountCents":4999}'
PID="$(id_of create-201)"
cap create-409-duplicate -X POST "$P" -H "$J" -d '{"orderId":"order-crud-1","amountCents":1}'
cap create-400-order-blank -X POST "$P" -H "$J" -d '{"orderId":" ","amountCents":1}'
cap create-400-amount-zero -X POST "$P" -H "$J" -d '{"orderId":"order-crud-2","amountCents":0}'
cap create-400-both -X POST "$P" -H "$J" -d '{"orderId":"","amountCents":-1}'
cap create-400-body-malformed -X POST "$P" -H "$J" -d '{"orderId":'
cap create-400-body-missing-field -X POST "$P" -H "$J" -d '{"orderId":"x"}'
cap get-200 "$P/$PID"
cap get-404 "$P/$MISSING"
cap get-400-malformed-id "$P/not-a-uuid"
cap delete-204 -X DELETE "$P/$PID"
cap delete-404 -X DELETE "$P/$PID"
cap delete-400-malformed-id -X DELETE "$P/not-a-uuid"

# Authorize.
A="$P/authorize"
auth() { local name=$1 order=$2 amount=$3 m=$4; cap "$name" -X POST "$A" -H "$J" -d "{\"orderId\":\"$order\",\"amountCents\":$amount,\"paymentMethodId\":\"$m\"}"; }
auth authorize-200 "$(o 1)" 4999 "$OK"
auth authorize-200-replay "$(o 1)" 4999 "$OK"
auth authorize-409-other-amount "$(o 1)" 5000 "$OK"
auth authorize-409-other-method "$(o 1)" 4999 "$DECLINE"
auth authorize-402-declined "$(o 2)" 4999 "$DECLINE"
auth authorize-402-declined-replay "$(o 2)" 4999 "$DECLINE"
auth authorize-404-method "$(o 3)" 4999 "$MISSING"
auth authorize-400-amount "$(o 3)" 0 "$OK"
auth authorize-400-order "   " 4999 "$OK"
auth authorize-400-method-id "$(o 3)" 4999 nope
cap authorize-400-body-malformed -X POST "$A" -H "$J" -d '{"orderId":'
cap create-201-pending -X POST "$P" -H "$J" -d "{\"orderId\":\"$(o 4)\",\"amountCents\":4999}"
auth authorize-409-pending "$(o 4)" 4999 "$OK"
auth authorize-200-text-order "order-not-a-uuid" 100 "$OK"
payments > "$OUT/db/payments-after-authorize.txt"
outbox > "$OUT/db/outbox-after-authorize.txt"

# Consumers. 10: captured. 11: capture declined → failed. 12: DispatchFailed → voided.
# 13: OrderCancelled → voided. 14: voided, then DispatchConfirmed → flag. 15: captured,
# then OrderCancelled → flag. 16: captured, then DispatchFailed → flag. 17: captured
# twice. 18: unknown order. 19: declined (failed), then DispatchConfirmed → flag.
auth authorize-200-order-10 "$(o 10)" 4999 "$OK"
auth authorize-200-order-11 "$(o 11)" 4999 "$CAPDECLINE"
for n in 12 13 14 15 16 17; do auth "authorize-200-order-$n" "$(o $n)" 4999 "$OK"; done
auth authorize-402-order-19 "$(o 19)" 4999 "$DECLINE"
produce fulfilment-events "$(o 10)" "$(dispatched 1 "$(o 10)")"
produce fulfilment-events "$(o 11)" "$(dispatched 2 "$(o 11)")"
produce fulfilment-events "$(o 12)" "$(failed 3 "$(o 12)")"
produce order-events "$(o 13)" "$(cancelled 4 "$(o 13)")"
produce order-events "$(o 14)" "$(cancelled 5 "$(o 14)")"
produce fulfilment-events "$(o 15)" "$(dispatched 6 "$(o 15)")"
produce fulfilment-events "$(o 16)" "$(dispatched 7 "$(o 16)")"
produce fulfilment-events "$(o 17)" "$(dispatched 8 "$(o 17)")"
produce fulfilment-events "$(o 17)" "$(dispatched 9 "$(o 17)")"
produce fulfilment-events "$(o 18)" "$(dispatched 10 "$(o 18)")"
produce fulfilment-events "$(o 19)" "$(dispatched 11 "$(o 19)")"
settle
produce fulfilment-events "$(o 14)" "$(dispatched 12 "$(o 14)")"
produce order-events "$(o 15)" "$(cancelled 13 "$(o 15)")"
produce fulfilment-events "$(o 16)" "$(failed 14 "$(o 16)")"
produce order-events "$(o 13)" "$(cancelled 15 "$(o 13)")"
produce fulfilment-events "$(o 12)" "$(failed 16 "$(o 12)")"
produce order-events k-bad '{not json'
produce order-events k-unrelated "$(envelope 20 OrderPlaced '{"orderId":"x"}')"
produce order-events k-bad-payload "$(envelope 21 OrderCancelled '{"customerId":"c"}')"
produce fulfilment-events k-bad '{not json'
produce fulfilment-events k-unrelated "$(envelope 22 PickStarted '{"orderId":"x"}')"
produce fulfilment-events k-bad-payload "$(envelope 23 DispatchFailed '{"orderId":"x"}')"
produce fulfilment-events k-no-items "$(envelope 24 DispatchConfirmed "{\"orderId\":\"$(o 18)\",\"trackingNo\":\"T\"}")"
settle
payments > "$OUT/db/payments-after-events.txt"
outbox > "$OUT/db/outbox-after-events.txt"
psql -c "SELECT order_id, reason, status FROM payment_reconciliation ORDER BY order_id" > "$OUT/db/reconciliation.txt"
for t in order-events-dlq fulfilment-events-dlq; do
  kbin kafka-console-consumer --topic "$t" --from-beginning --timeout-ms 5000 \
    --property print.key=true --property print.headers=true 2> /dev/null > "$OUT/kafka/$t.txt" || true
done
kbin kafka-consumer-groups --describe --all-groups 2> /dev/null \
  | awk 'NF {print $1, $2, $3, $4, $5}' | sort > "$OUT/kafka/consumer-groups.txt" || true

# The operator's expire.
TOKEN='Authorization: Bearer dev-operator-token'
E() { printf '%s/payments/authorizations/%s/expire' "$B" "$1"; }
auth authorize-200-order-20 "$(o 20)" 4999 "$OK"
cap expire-401-no-token -X POST "$(E "$(o 20)")"
cap expire-401-wrong-token -X POST "$(E "$(o 20)")" -H 'Authorization: Bearer wrong'
cap expire-404 -X POST "$(E "$MISSING")" -H "$TOKEN"
cap expire-409-captured -X POST "$(E "$(o 10)")" -H "$TOKEN"
cap expire-409-failed -X POST "$(E "$(o 2)")" -H "$TOKEN"
cap expire-200 -X POST "$(E "$(o 20)")" -H "$TOKEN"
cap expire-409-again -X POST "$(E "$(o 20)")" -H "$TOKEN"
auth authorize-409-expired-replay "$(o 20)" 4999 "$OK"
outbox > "$OUT/db/outbox-after-expire.txt"

# Reconciliations.
cap recon-200 "$B/reconciliations"
cap recon-200-open "$B/reconciliations?status=open"
cap recon-200-order "$B/reconciliations?orderId=$(o 14)"
cap recon-200-order-unknown "$B/reconciliations?orderId=nope"
cap recon-400-status "$B/reconciliations?status=closed"
cap resolve-401-no-token -X PATCH "$B/reconciliations/$(o 14)" -H "$J" -d '{"status":"resolved"}'
cap resolve-401-wrong-token -X PATCH "$B/reconciliations/$(o 14)" -H "$J" -H 'Authorization: Bearer wrong' -d '{"status":"resolved"}'
cap resolve-400-status -X PATCH "$B/reconciliations/$(o 14)" -H "$J" -H "$TOKEN" -d '{"status":"open"}'
cap resolve-404 -X PATCH "$B/reconciliations/$MISSING" -H "$J" -H "$TOKEN" -d '{"status":"resolved"}'
cap resolve-200 -X PATCH "$B/reconciliations/$(o 14)" -H "$J" -H "$TOKEN" -d '{"status":"resolved","note":"Refunded manually"}'
cap resolve-200-again -X PATCH "$B/reconciliations/$(o 14)" -H "$J" -H 'Authorization: bearer  dev-operator-token ' -d '{"status":"resolved","note":"second"}'
cap recon-200-resolved "$B/reconciliations?status=resolved"

cap unknown-path "$B/nope"
cap method-not-allowed -X PUT "$P"
cap cors-preflight -X OPTIONS "$P/authorize" -H 'Origin: http://localhost:5173' \
  -H 'Access-Control-Request-Method: POST' -H 'Access-Control-Request-Headers: Content-Type'
cap cors-simple "$P/$MISSING" -H 'Origin: http://localhost:5173'
dc exec -T postgres pg_dump -s -U payment payment > "$OUT/schema.sql"
curl -s http://localhost:9090/metrics > "$OUT/metrics.txt" || true

dc stop postgres > /dev/null
cap_down health-ready-postgres-down "$B/health/ready"
cap_down get-500-postgres-down "$P/$MISSING"
cap_down health-postgres-down "$B/health"
# Laptop paths out of the JVM's warnings once it has stopped, as the older capture
# scripts do (gluon bin/sandbox-export's CAPTURE_EDITS; its export refuses them).
kill $SVC 2>/dev/null || true
wait $SVC 2>/dev/null || true
sed -i '' -e "s#$GLUON#/Users/<user>/<path-to>/gluon#g" -e "s#$HOME#/Users/<user>#g" "$OUT/stdout.log"
echo "captured: $OUT"

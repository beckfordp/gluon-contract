#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Captures the Scala order-service's contract artifacts on the laptop (gluon all-Rust
# Stage A, order RED track), as contracts/payment-service/capture.sh does for payment:
# docs; checkout (placed, each validation 400, out of stock, declined, unknown method,
# a callee unavailable) and the calls it makes; get, history (and its Redis cache), the
# admin list; cancel by customer and operator, idempotent, refused; delete; the two
# consumers (payment-events, fulfilment-events) and the outbox rows, flags and audit
# they write; records it can't act on; reconciliations and operator auth; CORS;
# readiness and reads with Postgres down; a record dead-lettered with Postgres down.
# Inventory and payment are the harness's stubs (capture_stubs.py). Its own compose
# project (Kafka on host port 19092: gluon-local holds 9092).
# From gluon's root with GITHUB_ACTOR/GITHUB_TOKEN exported, Docker running and ports
# 5432, 6379, 19092, 8080, 9090 free.
#   tests/contract/contracts/order-service/capture.sh [OUT]
# OUT defaults to tests/contract/contracts/order-service/<today>.
set -euo pipefail
GLUON="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
OUT="${1:-$GLUON/tests/contract/contracts/order-service/$(date +%Y%m%d)}"
cd "$GLUON/services/order-service"
rm -rf "$OUT"; mkdir -p "$OUT/http" "$OUT/kafka" "$OUT/db" "$OUT/redis" "$OUT/stubs"
B=http://localhost:8080
COMPOSE="$(mktemp -d)/compose.yml"
cat > "$COMPOSE" <<'YML'
name: order-capture
services:
  postgres:
    image: postgres:16-alpine
    environment: {POSTGRES_DB: order, POSTGRES_USER: order, POSTGRES_PASSWORD: order}
    ports: ["5432:5432"]
    healthcheck: {test: ["CMD-SHELL", "pg_isready -U order"], interval: 2s, timeout: 5s, retries: 30}
  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
    healthcheck: {test: ["CMD", "redis-cli", "ping"], interval: 2s, timeout: 5s, retries: 30}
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
  echo "- order-service commit: $(git rev-parse HEAD)"
  echo "- dirty: $(git status --porcelain | wc -l | tr -d ' ') files"
  echo "- captured: $(date -u +%Y-%m-%dT%H:%M:%SZ) by tests/contract/contracts/order-service/capture.sh"
  echo "- callees: capture_stubs.py (the harness's inventory-service and payment-service stubs)"
  echo "- $(java -version 2>&1 | head -1)"; } > "$OUT/PROVENANCE.md"

# compile first: a cold `stage` can run asyncApiGenerateSpec before the classes exist.
sbt -batch clean compile stage < /dev/null
dc down -v > /dev/null 2>&1 || true
dc up -d --wait
kbin() { local tool=$1; shift; dc exec -T kafka "/opt/kafka/bin/$tool.sh" --bootstrap-server localhost:29092 "$@"; }
for t in payment-events fulfilment-events payment-events-dlq fulfilment-events-dlq; do
  kbin kafka-topics --create --if-not-exists --topic "$t" --partitions 1 --replication-factor 1 > /dev/null
done
(cd "$GLUON/tests/contract" && exec .venv/bin/python contracts/order-service/capture_stubs.py "$OUT") < /dev/null &
STUBS=$!
for _ in $(seq 1 60); do [ -s "$OUT/stubs/urls.env" ] && break; sleep 0.5; done
set -a; . "$OUT/stubs/urls.env"; set +a
KAFKA_BOOTSTRAP_SERVERS=localhost:19092 REDIS_URI=redis://localhost:6379 \
  ./target/universal/stage/bin/order-service > "$OUT/stdout.log" 2>&1 < /dev/null &
SVC=$!
trap 'kill $SVC 2>/dev/null || true; kill $STUBS 2>/dev/null || true; dc down -v > /dev/null 2>&1 || true' EXIT
for _ in $(seq 1 90); do curl -sf "$B/health/ready" > /dev/null && break; sleep 1; done

cap() { local name=$1; shift; curl -si "$@" > "$OUT/http/$name.txt"; }
cap_down() {
  local name=$1; shift
  curl -si -m 20 "$@" > "$OUT/http/$name.txt" || echo "(no answer: curl exit $?)" >> "$OUT/http/$name.txt"
}
J='Content-Type: application/json'
id_of() { grep -o '"id":"[^"]*"' "$OUT/http/$1.txt" | head -1 | cut -d'"' -f4; }
MISSING=00000000-0000-4000-8000-000000000000
psql() { dc exec -T postgres psql -U order order -At "$@"; }
rcli() { dc exec -T redis redis-cli "$@"; }
produce() {  # produce TOPIC KEY VALUE
  printf '%s\t%s\n' "$2" "$3" | kbin kafka-console-producer --topic "$1" \
    --property parse.key=true --property key.separator=$'\t' > /dev/null
}
envelope() {  # envelope N TYPE PAYLOAD
  printf '{"eventId":"e0000000-0000-4000-8000-0000000000%02d","eventType":"%s","timestamp":"2026-11-23T10:00:00Z","source":"capture","correlationId":"c-%s","payload":%s}' "$1" "$2" "$1" "$3"
}
settle() { sleep 4; }
unavailable() { touch "$OUT/stubs/$1-503"; }
available() { rm -f "$OUT/stubs/$1-503"; }

METHOD=9b2e4c7a-1f3d-4a6b-8c5e-2d7f0a1b3c4e
DECLINING=00000000-0000-4000-8000-00000000d402
UNKNOWN=00000000-0000-4000-8000-000000000404
CUST=7d1e4b2a-9c3f-4e8a-b5d6-1f2a3b4c5d6e
ADDR='{"line1":"1 Example Street","line2":"Flat 2","city":"London","postalCode":"EC1A 1AA","country":"GB"}'
ITEMS='[{"sku":"SKU-MUG-001","productName":"Gluon Mug","unitPriceCents":1299,"quantity":2},{"sku":"SKU-CUP-002","productName":"Cup","unitPriceCents":500,"quantity":1}]'
O="$B/orders"
checkout() {  # checkout NAME [ITEMS] [METHOD] [ADDRESS] [EXTRA] [CUSTOMER]
  local name=$1 items=${2:-$ITEMS} method=${3:-$METHOD} addr=${4:-$ADDR} extra=${5:-} cust=${6:-$CUST}
  cap "$name" -X POST "$O" -H "$J" -d "{\"customerId\":\"$cust\",\"items\":$items,\"shippingAddress\":$addr,\"paymentMethodId\":\"$method\"$extra}"
}
placed() { checkout "$1" "${2:-$ITEMS}" "$METHOD" "$ADDR" "" "${3:-$CUST}"; id_of "$1"; }

curl -s "$B/docs/docs.yaml" > "$OUT/openapi.yaml"
cap docs "$B/docs"
cap docs-slash "$B/docs/"
cap asyncapi-json "$B/docs/asyncapi.json"
cap asyncapi-slash "$B/docs/asyncapi/"
cap health "$B/health"
cap health-ready "$B/health/ready"

# Checkout.
checkout checkout-201
ORDER="$(id_of checkout-201)"
checkout checkout-201-guest "$ITEMS" "$METHOD" "$ADDR" ',"email":"  Guest@Example.COM "' 0f0e0d0c-0b0a-4909-8807-060504030201
checkout checkout-201-email-blank "$ITEMS" "$METHOD" "$ADDR" ',"email":"  "'
checkout checkout-201-no-line2 "$ITEMS" "$METHOD" '{"line1":"1","city":"London","postalCode":"EC1A 1AA","country":"GB"}'
checkout checkout-400-items-empty '[]'
checkout checkout-400-quantity '[{"sku":"SKU-A","productName":"A","unitPriceCents":100,"quantity":0}]'
checkout checkout-400-price '[{"sku":"SKU-A","productName":"A","unitPriceCents":-1,"quantity":1}]'
checkout checkout-400-total-overflow '[{"sku":"SKU-A","productName":"A","unitPriceCents":2147483647,"quantity":2}]'
checkout checkout-400-line1 "$ITEMS" "$METHOD" '{"line1":" ","city":"London","postalCode":"EC1A 1AA","country":"GB"}'
checkout checkout-400-city "$ITEMS" "$METHOD" '{"line1":"1","city":"","postalCode":"EC1A 1AA","country":"GB"}'
checkout checkout-400-postal "$ITEMS" "$METHOD" '{"line1":"1","city":"London","postalCode":" ","country":"GB"}'
checkout checkout-400-country "$ITEMS" "$METHOD" '{"line1":"1","city":"London","postalCode":"EC1A 1AA","country":"gb"}'
checkout checkout-400-method-id "$ITEMS" nope
checkout checkout-400-email "$ITEMS" "$METHOD" "$ADDR" ',"email":"not-an-email"'
checkout checkout-400-quantity-then-country '[{"sku":"SKU-A","productName":"A","unitPriceCents":100,"quantity":0}]' "$METHOD" '{"line1":"1","city":"London","postalCode":"P","country":"gb"}'
cap checkout-400-body-malformed -X POST "$O" -H "$J" -d '{"customerId":'
cap checkout-400-body-missing-field -X POST "$O" -H "$J" -d "{\"customerId\":\"$CUST\",\"items\":$ITEMS}"
checkout checkout-409-stock '[{"sku":"SKU-A","productName":"A","unitPriceCents":100,"quantity":1},{"sku":"SKU-OUT-1","productName":"B","unitPriceCents":100,"quantity":3}]'
checkout checkout-402-declined "$ITEMS" "$DECLINING"
checkout checkout-400-method-unknown "$ITEMS" "$UNKNOWN"
psql -c "SELECT count(*) FROM \"order\"" > "$OUT/db/orders-after-checkout.txt"

# Reads.
cap get-200 "$O/$ORDER"
cap get-200-guest "$O/$(id_of checkout-201-guest)"
cap get-404 "$O/$MISSING"
cap get-400-malformed-id "$O/not-a-uuid"
HIST=11111111-2222-4333-8444-555555555555
H1="$(placed history-201-first "$ITEMS" "$HIST")"
H2="$(placed history-201-second "$ITEMS" "$HIST")"
cap history-200 "$O?customerId=$HIST"
rcli KEYS 'order-history:*' > "$OUT/redis/keys.txt"
rcli TTL "order-history:v2:$HIST" > "$OUT/redis/ttl.txt"
rcli GET "order-history:v2:$HIST" > "$OUT/redis/value.txt"
placed history-201-third "$ITEMS" "$HIST" > /dev/null
cap history-200-cached-stale "$O?customerId=$HIST"
rcli DEL "order-history:v2:$HIST" > /dev/null
cap history-200-after-expiry "$O?customerId=$HIST"
cap history-200-unknown "$O?customerId=nobody"
cap history-400-no-customer "$O"
cap admin-200 "$B/admin/orders"
cap admin-200-status "$B/admin/orders?status=authorized&customerId=$HIST"
cap admin-200-customer "$B/admin/orders?customerId=$HIST"
cap admin-200-blank "$B/admin/orders?status=%20&customerId="
cap admin-400-status "$B/admin/orders?status=shipped"

# Cancel and delete.
TOKEN='Authorization: Bearer dev-operator-token'
C1="$(placed cancel-201-customer)"
C2="$(placed cancel-201-operator)"
patch() { local name=$1 id=$2 status=$3; shift 3; cap "$name" -X PATCH "$O/$id" -H "$J" "$@" -d "{\"status\":\"$status\"}"; }
patch cancel-200 "$C1" cancelled
patch cancel-200-again "$C1" cancelled
cap cancel-put-200-operator -X PUT "$O/$C2" -H "$J" -H 'Authorization: bearer  dev-operator-token ' -d '{"status":"cancelled"}'
patch cancel-401-wrong-token "$ORDER" cancelled -H 'Authorization: Bearer wrong'
patch cancel-401-not-bearer "$ORDER" cancelled -H 'Authorization: Basic dev-operator-token'
patch cancel-400-status "$ORDER" 'shipped!'
patch cancel-409-other-status "$ORDER" confirmed
patch cancel-404 "$MISSING" cancelled
patch cancel-400-malformed-id not-a-uuid cancelled
cap cancel-400-body-malformed -X PATCH "$O/$ORDER" -H "$J" -d '{"status":'
D1="$(placed delete-201)"
cap delete-204 -X DELETE "$O/$D1"
cap delete-404 -X DELETE "$O/$D1"
cap delete-400-malformed-id -X DELETE "$O/not-a-uuid"

# Consumers. E1: captured → confirmed. E2: dispatched, then captured → confirmed.
# E3: capture failed → payment_failed (flag). E4: expired → cancelled. E5: dispatch
# failed → dispatch_failed, released. E6: cancelled, then DispatchConfirmed → flag.
# E7: captured twice (no flag). E8: confirmed, then expired → flag. E9: dispatch
# failed with the release failing → flag. E10: dispatched, then DispatchFailed → flag.
for n in 1 2 3 4 5 6 7 8 9 10; do eval "E$n=\$(placed events-201-$n)"; done
captured() { envelope "$1" PaymentCaptured "{\"orderId\":\"$2\",\"amountCents\":3098,\"timestamp\":\"2026-11-23T10:00:00Z\"}"; }
capfailed() { envelope "$1" PaymentFailed "{\"orderId\":\"$2\",\"paymentId\":\"9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d\",\"amountCents\":3098,\"reason\":\"capture_declined\",\"timestamp\":\"2026-11-23T10:00:00Z\"}"; }
expired() { envelope "$1" PaymentAuthorizationExpired "{\"orderId\":\"$2\",\"timestamp\":\"2026-11-23T10:00:00Z\"}"; }
DITEMS='[{"sku":"SKU-MUG-001","productName":"Gluon Mug","quantity":2,"unitPriceCents":1299}]'
dispatched() { envelope "$1" DispatchConfirmed "{\"orderId\":\"$2\",\"trackingNo\":\"TRK-$1\",\"items\":$DITEMS}"; }
dfailed() { envelope "$1" DispatchFailed "{\"orderId\":\"$2\",\"reason\":\"carrier_unavailable\"}"; }
patch events-cancel-6 "$E6" cancelled
produce payment-events "$E1" "$(captured 1 "$E1")"
produce fulfilment-events "$E2" "$(dispatched 2 "$E2")"
produce payment-events "$E3" "$(capfailed 3 "$E3")"
produce payment-events "$E4" "$(expired 4 "$E4")"
produce fulfilment-events "$E5" "$(dfailed 5 "$E5")"
produce fulfilment-events "$E6" "$(dispatched 6 "$E6")"
produce payment-events "$E7" "$(captured 7 "$E7")"
produce payment-events "$E8" "$(captured 8 "$E8")"
produce fulfilment-events "$E10" "$(dispatched 9 "$E10")"
settle
produce payment-events "$E2" "$(captured 10 "$E2")"
produce payment-events "$E7" "$(captured 11 "$E7")"
produce payment-events "$E8" "$(expired 12 "$E8")"
produce fulfilment-events "$E10" "$(dfailed 13 "$E10")"
unavailable inventory-service
produce fulfilment-events "$E9" "$(dfailed 14 "$E9")"
settle
available inventory-service
produce payment-events k-unknown "$(captured 15 "$MISSING")"
produce payment-events k-bad '{not json'
produce payment-events k-unrelated "$(envelope 16 PaymentAuthorized "{\"orderId\":\"$E1\"}")"
produce payment-events k-bad-payload "$(envelope 17 PaymentCaptured '{"orderId":"x"}')"
produce payment-events k-bad-order-id "$(captured 18 not-a-uuid)"
produce fulfilment-events k-unknown "$(dfailed 19 "$MISSING")"
produce fulfilment-events k-bad '{not json'
produce fulfilment-events k-unrelated "$(envelope 20 PickStarted "{\"orderId\":\"$E1\"}")"
produce fulfilment-events k-no-items "$(envelope 21 DispatchConfirmed "{\"orderId\":\"$E1\",\"trackingNo\":\"T\"}")"
settle
for n in 1 2 3 4 5 6 7 8 9 10; do eval "cap events-get-$n \"\$O/\$E$n\""; done
psql -c "SELECT id, status FROM \"order\" ORDER BY created_at" > "$OUT/db/orders-after-events.txt"
psql -c "SELECT aggregate_id, correlation_id, trace_parent IS NOT NULL, payload->>'eventType', payload->>'source', payload->'payload' FROM outbox_events ORDER BY created_at, aggregate_id" > "$OUT/db/outbox.txt"
psql -c "SELECT order_id, reason, status FROM order_reconciliation ORDER BY created_at" > "$OUT/db/reconciliation.txt"
psql -c "SELECT order_id, actor_type, actor_id, reason FROM order_cancellation_audit ORDER BY created_at" > "$OUT/db/cancellation-audit.txt"
printf 'E1=%s\nE2=%s\nE3=%s\nE4=%s\nE5=%s\nE6=%s\nE7=%s\nE8=%s\nE9=%s\nE10=%s\nC1=%s\nC2=%s\n' \
  "$E1" "$E2" "$E3" "$E4" "$E5" "$E6" "$E7" "$E8" "$E9" "$E10" "$C1" "$C2" > "$OUT/db/order-ids.txt"

# Reconciliations.
cap recon-200 "$B/reconciliations"
cap recon-200-open "$B/reconciliations?status=open"
cap recon-200-order "$B/reconciliations?orderId=$E6"
cap recon-200-order-unknown "$B/reconciliations?orderId=nope"
cap recon-400-status "$B/reconciliations?status=closed"
cap resolve-401-no-token -X PATCH "$B/reconciliations/$E6" -H "$J" -d '{"status":"resolved"}'
cap resolve-401-wrong-token -X PATCH "$B/reconciliations/$E6" -H "$J" -H 'Authorization: Bearer wrong' -d '{"status":"resolved"}'
cap resolve-400-status -X PATCH "$B/reconciliations/$E6" -H "$J" -H "$TOKEN" -d '{"status":"open"}'
cap resolve-404 -X PATCH "$B/reconciliations/$MISSING" -H "$J" -H "$TOKEN" -d '{"status":"resolved"}'
cap resolve-200 -X PATCH "$B/reconciliations/$E6" -H "$J" -H "$TOKEN" -d '{"status":"resolved","note":" Refunded manually "}'
cap resolve-200-again -X PATCH "$B/reconciliations/$E6" -H "$J" -H "$TOKEN" -d '{"status":"resolved","note":"second"}'
cap recon-200-resolved "$B/reconciliations?status=resolved"

cap unknown-path "$B/nope"
cap method-not-allowed -X PUT "$O"
cap cors-preflight -X OPTIONS "$O/$ORDER" -H 'Origin: http://localhost:5173' \
  -H 'Access-Control-Request-Method: PATCH' -H 'Access-Control-Request-Headers: Content-Type, Authorization'
cap cors-simple "$O/$MISSING" -H 'Origin: http://localhost:5173'
dc exec -T postgres pg_dump -s -U order order > "$OUT/schema.sql"
curl -s http://localhost:9090/metrics > "$OUT/metrics.txt" || true

# A callee unavailable (last: each opens its client's breaker for 30s).
unavailable payment-service
checkout checkout-503-payment
available payment-service
unavailable inventory-service
checkout checkout-503-inventory
available inventory-service

# Redis down: history falls back to Postgres (or hangs).
dc stop redis > /dev/null
cap_down history-redis-down "$O?customerId=$HIST"
cap_down health-ready-redis-down "$B/health/ready"
dc start redis > /dev/null

# Postgres down: readiness, a read, and a record dead-lettered after its retries.
dc stop postgres > /dev/null
cap_down health-ready-postgres-down "$B/health/ready"
cap_down get-500-postgres-down "$O/$MISSING"
cap_down health-postgres-down "$B/health"
produce payment-events "$E5" "$(captured 22 "$E5")"
produce fulfilment-events "$E5" "$(dispatched 23 "$E5")"
sleep 20
for t in payment-events-dlq fulfilment-events-dlq; do
  kbin kafka-console-consumer --topic "$t" --from-beginning --timeout-ms 5000 \
    --property print.key=true --property print.headers=true 2> /dev/null > "$OUT/kafka/$t.txt" || true
done
kbin kafka-consumer-groups --describe --all-groups 2> /dev/null \
  | awk 'NF {print $1, $2, $3, $4, $5}' | sort > "$OUT/kafka/consumer-groups.txt" || true
kill $SVC 2>/dev/null || true
kill -TERM $STUBS 2>/dev/null || true
wait $STUBS 2>/dev/null || true
# Laptop paths out of the JVM's warnings once it has stopped, as the older capture
# scripts do (gluon bin/sandbox-export's CAPTURE_EDITS; its export refuses them).
kill $SVC 2>/dev/null || true
wait $SVC 2>/dev/null || true
sed -i '' -e "s#$GLUON#/Users/<user>/<path-to>/gluon#g" -e "s#$HOME#/Users/<user>#g" "$OUT/stdout.log"
echo "captured: $OUT"

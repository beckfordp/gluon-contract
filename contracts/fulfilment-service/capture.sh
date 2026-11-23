#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Captures the Scala fulfilment-service's contract artifacts on the laptop (gluon all-Rust
# Stage A, fulfilment RED track), as contracts/order-service/capture.sh does for order:
# docs; PaymentAuthorized creating tasks from order-service's snapshot (found, no address,
# unknown, a duplicate) and the records it can't act on; the list and its filter; the
# operator steps and their refusals; simulate-next; OrderCancelled aborting, skipped and
# flagged, and the records dead-lettered; the outbox rows; reconciliations and operator
# auth; CORS; order-service unavailable; readiness and reads with Postgres down.
# order-service is the harness's stub (capture_stubs.py). Its own compose project (Kafka
# on host port 19092: gluon-local holds 9092).
# project (Kafka on host port 19092: gluon-local holds 9092).
# From gluon's root with GITHUB_ACTOR/GITHUB_TOKEN exported, Docker running and ports
# 5432, 19092, 8080, 9090 free.
#   tests/contract/contracts/fulfilment-service/capture.sh [OUT]
# OUT defaults to tests/contract/contracts/fulfilment-service/<today>.
set -euo pipefail
GLUON="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
OUT="${1:-$GLUON/tests/contract/contracts/fulfilment-service/$(date +%Y%m%d)}"
cd "$GLUON/services/fulfilment-service"
rm -rf "$OUT"; mkdir -p "$OUT/http" "$OUT/kafka" "$OUT/db" "$OUT/stubs"
B=http://localhost:8080
COMPOSE="$(mktemp -d)/compose.yml"
cat > "$COMPOSE" <<'YML'
name: fulfilment-capture
services:
  postgres:
    image: postgres:16-alpine
    environment: {POSTGRES_DB: fulfilment, POSTGRES_USER: fulfilment, POSTGRES_PASSWORD: fulfilment}
    ports: ["5432:5432"]
    healthcheck: {test: ["CMD-SHELL", "pg_isready -U fulfilment"], interval: 2s, timeout: 5s, retries: 30}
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
  echo "- fulfilment-service commit: $(git rev-parse HEAD)"
  echo "- dirty: $(git status --porcelain | wc -l | tr -d ' ') files"
  echo "- captured: $(date -u +%Y-%m-%dT%H:%M:%SZ) by tests/contract/contracts/fulfilment-service/capture.sh"
  echo "- callees: capture_stubs.py (the harness's order-service stub)"
  echo "- $(java -version 2>&1 | head -1)"; } > "$OUT/PROVENANCE.md"

# compile first: a cold `stage` can run asyncApiGenerateSpec before the classes exist.
sbt -batch clean compile stage < /dev/null
dc down -v > /dev/null 2>&1 || true
dc up -d --wait
kbin() { local tool=$1; shift; dc exec -T kafka "/opt/kafka/bin/$tool.sh" --bootstrap-server localhost:29092 "$@"; }
for t in payment-events order-events payment-events-dlq order-events-dlq; do
  kbin kafka-topics --create --if-not-exists --topic "$t" --partitions 1 --replication-factor 1 > /dev/null
done
(cd "$GLUON/tests/contract" && exec .venv/bin/python contracts/fulfilment-service/capture_stubs.py "$OUT") < /dev/null &
STUBS=$!
for _ in $(seq 1 60); do [ -s "$OUT/stubs/urls.env" ] && break; sleep 0.5; done
set -a; . "$OUT/stubs/urls.env"; set +a
KAFKA_BOOTSTRAP_SERVERS=localhost:19092 FULFILMENT_SIMULATION_ENABLED=true \
  ./target/universal/stage/bin/fulfilment-service > "$OUT/stdout.log" 2>&1 < /dev/null &
SVC=$!
trap 'kill $SVC 2>/dev/null || true; kill $STUBS 2>/dev/null || true; dc down -v > /dev/null 2>&1 || true' EXIT
for _ in $(seq 1 90); do curl -sf "$B/health/ready" > /dev/null && break; sleep 1; done

cap() { local name=$1; shift; curl -si "$@" > "$OUT/http/$name.txt"; }
cap_down() {
  local name=$1; shift
  curl -si -m 20 "$@" > "$OUT/http/$name.txt" || echo "(no answer: curl exit $?)" >> "$OUT/http/$name.txt"
}
J='Content-Type: application/json'
TOKEN='Authorization: Bearer dev-operator-token'
MISSING=00000000-0000-4000-8000-000000000000
psql() { dc exec -T postgres psql -U fulfilment fulfilment -At "$@"; }
produce() {  # produce TOPIC KEY VALUE
  printf '%s\t%s\n' "$2" "$3" | kbin kafka-console-producer --topic "$1" \
    --property parse.key=true --property key.separator=$'\t' > /dev/null
}
envelope() {  # envelope N TYPE PAYLOAD
  printf '{"eventId":"e0000000-0000-4000-8000-0000000000%02d","eventType":"%s","timestamp":"2026-11-23T10:00:00Z","source":"capture","correlationId":"c-%s","payload":%s}' "$1" "$2" "$1" "$3"
}
authorized() {  # authorized N ORDER
  envelope "$1" PaymentAuthorized "{\"orderId\":\"$2\",\"authId\":\"auth-$1\",\"expiresAt\":\"2026-11-30T10:00:00Z\",\"timestamp\":\"2026-11-23T10:00:00Z\"}"
}
cancelled() {  # cancelled N ORDER
  envelope "$1" OrderCancelled "{\"orderId\":\"$2\",\"customerId\":\"7d1e4b2a-9c3f-4e8a-b5d6-1f2a3b4c5d6e\",\"timestamp\":\"2026-11-23T10:00:00Z\",\"reason\":\"customer\",\"actor\":{\"type\":\"customer\",\"id\":\"7d1e4b2a-9c3f-4e8a-b5d6-1f2a3b4c5d6e\"}}"
}
settle() { sleep 4; }
unavailable() { touch "$OUT/stubs/$1-503"; }
available() { rm -f "$OUT/stubs/$1-503"; }
T="$B/fulfilment-tasks"
task() { printf 'f1f1f1f1-0000-4000-8000-0000000000%02d' "$1"; }
NOADDR=f2f2f2f2-0000-4000-8000-000000000001
UNKNOWN=3f2b8c1e-7a4d-4e9b-9c2a-1d5e6f7a8b90

curl -s "$B/docs/docs.yaml" > "$OUT/openapi.yaml"
cap docs "$B/docs"
cap docs-slash "$B/docs/"
cap asyncapi-json "$B/docs/asyncapi.json"
cap asyncapi-slash "$B/docs/asyncapi/"
cap health "$B/health"
cap health-ready "$B/health/ready"

# PaymentAuthorized: a task per order from order-service's snapshot.
for n in 1 2 3 4 5 6 7 8 9 10 11; do produce payment-events "$(task $n)" "$(authorized $n "$(task $n)")"; done
produce payment-events "$(task 1)" "$(authorized 12 "$(task 1)")"
produce payment-events "$NOADDR" "$(authorized 13 "$NOADDR")"
produce payment-events "$UNKNOWN" "$(authorized 14 "$UNKNOWN")"
produce payment-events p1 'not json'
produce payment-events p2 "$(envelope 15 PaymentAuthorized '{"orderId":"x"}')"
produce payment-events p3 "$(authorized 16 not-a-uuid)"
captured_payload="{\"orderId\":\"$(task 1)\",\"amountCents\":1,\"timestamp\":\"2026-11-23T10:00:00Z\"}"
produce payment-events p4 "$(envelope 17 PaymentCaptured "$captured_payload")"
settle
psql -c "select order_id, state, items, shipping_address, tracking_no, carrier, failure_reason, created_at = updated_at from fulfilment_task order by order_id" > "$OUT/db/tasks-after-authorized.txt"

# The list.
cap list-200 "$T"
cap list-200-pending "$T?state=PENDING"
cap list-400-state "$T?state=SHIPPED"
cap list-400-state-lower "$T?state=pending"
cap list-400-state-blank "$T?state="

# Operator steps.
F1="$(task 1)"; F2="$(task 2)"
cap pack-409-pending -X POST "$T/$F1/pack"
cap dispatch-409-pending -X POST "$T/$F1/dispatch" -H "$J" -d '{"trackingNo":"GLN-1","carrier":"DHL"}'
cap start-picking-200 -X POST "$T/$F1/start-picking"
cap start-picking-409-again -X POST "$T/$F1/start-picking"
cap pack-200 -X POST "$T/$F1/pack"
cap pack-409-again -X POST "$T/$F1/pack"
cap dispatch-400-blank -X POST "$T/$F1/dispatch" -H "$J" -d '{"trackingNo":" ","carrier":"DHL"}'
cap dispatch-400-body -X POST "$T/$F1/dispatch" -H "$J" -d '{"trackingNo":"GLN-1"}'
cap dispatch-400-malformed-body -X POST "$T/$F1/dispatch" -H "$J" -d '{"trackingNo":'
cap dispatch-200 -X POST "$T/$F1/dispatch" -H "$J" -d '{"trackingNo":" GLN-1A2B3C4D ","carrier":" DHL Express "}'
cap dispatch-409-again -X POST "$T/$F1/dispatch" -H "$J" -d '{"trackingNo":"GLN-2","carrier":"DHL"}'
cap fail-409-dispatched -X POST "$T/$F1/fail" -H "$J" -d '{"reason":"late"}'
cap fail-400-blank -X POST "$T/$F2/fail" -H "$J" -d '{"reason":"  "}'
cap fail-400-blank-missing -X POST "$T/$MISSING/fail" -H "$J" -d '{"reason":"  "}'
cap fail-200 -X POST "$T/$F2/fail" -H "$J" -d '{"reason":" carrier_unavailable "}'
cap fail-409-again -X POST "$T/$F2/fail" -H "$J" -d '{"reason":"again"}'
cap start-picking-404 -X POST "$T/$MISSING/start-picking"
cap pack-404 -X POST "$T/$MISSING/pack"
cap dispatch-404 -X POST "$T/$MISSING/dispatch" -H "$J" -d '{"trackingNo":"GLN-1","carrier":"DHL"}'
cap fail-404 -X POST "$T/$MISSING/fail" -H "$J" -d '{"reason":"x"}'
cap start-picking-400-malformed-id -X POST "$T/nope/start-picking"
cap pack-from-picking-then-fail -X POST "$T/$(task 9)/start-picking"
cap fail-200-picking -X POST "$T/$(task 9)/fail" -H "$J" -d '{"reason":"damaged"}'

# simulate-next.
F3="$(task 3)"
cap simulate-200-1 -X POST "$T/$F3/simulate-next" -H "$J" -d '{}'
cap simulate-200-2 -X POST "$T/$F3/simulate-next" -H "$J" -d '{}'
cap simulate-200-3 -X POST "$T/$F3/simulate-next" -H "$J" -d '{}'
cap simulate-409-terminal -X POST "$T/$F3/simulate-next" -H "$J" -d '{}'
cap simulate-200-force -X POST "$T/$(task 4)/simulate-next" -H "$J" -d '{"forceFailure":true}'
cap simulate-200-force-reason -X POST "$T/$(task 5)/simulate-next" -H "$J" -d '{"forceFailure":true,"reason":"lost in transit"}'
cap simulate-200-force-blank -X POST "$T/$(task 10)/simulate-next" -H "$J" -d '{"forceFailure":true,"reason":" "}'
cap simulate-200-force-false -X POST "$T/$(task 11)/simulate-next" -H "$J" -d '{"forceFailure":false}'
cap simulate-404 -X POST "$T/$MISSING/simulate-next" -H "$J" -d '{}'
cap simulate-400-no-body -X POST "$T/$(task 11)/simulate-next"

# OrderCancelled: aborts an undispatched task, flags a dispatched one.
cap start-picking-200-7 -X POST "$T/$(task 7)/start-picking"
produce order-events "$(task 6)" "$(cancelled 20 "$(task 6)")"
produce order-events "$(task 7)" "$(cancelled 21 "$(task 7)")"
produce order-events "$F1" "$(cancelled 22 "$F1")"
produce order-events "$F2" "$(cancelled 23 "$F2")"
produce order-events "$(task 6)" "$(cancelled 24 "$(task 6)")"
produce order-events "$MISSING" "$(cancelled 25 "$MISSING")"
no_reason="{\"orderId\":\"$(task 8)\",\"customerId\":\"c\",\"timestamp\":\"2026-11-23T10:00:00Z\"}"
produce order-events "$(task 8)" "$(envelope 26 OrderCancelled "$no_reason")"
produce order-events "$F1" "$(cancelled 27 "$F1")"
produce order-events o1 'not json'
produce order-events o2 "$(envelope 28 OrderCancelled '{"orderId":"x"}')"
produce order-events o3 "$(cancelled 29 not-a-uuid)"
confirmed_payload="{\"orderId\":\"$(task 5)\",\"customerId\":\"c\",\"timestamp\":\"2026-11-23T10:00:00Z\"}"
produce order-events o4 "$(envelope 30 OrderConfirmed "$confirmed_payload")"
sleep 10
psql -c "select order_id, state, tracking_no, carrier, failure_reason from fulfilment_task order by order_id" > "$OUT/db/tasks-after-events.txt"
psql -c "select aggregate_id, correlation_id, payload, trace_parent is not null from outbox_events order by created_at, aggregate_id" > "$OUT/db/outbox.txt"
psql -c "select order_id, reason, status from fulfilment_reconciliation order by order_id" > "$OUT/db/reconciliation.txt"
cap list-200-after "$T"
cap list-200-cancelled "$T?state=CANCELLED"

# Reconciliations.
cap recon-200 "$B/reconciliations"
cap recon-200-open "$B/reconciliations?status=open"
cap recon-200-order "$B/reconciliations?orderId=$F1"
cap recon-200-order-unknown "$B/reconciliations?orderId=nope"
cap recon-400-status "$B/reconciliations?status=closed"
cap resolve-401-no-token -X PATCH "$B/reconciliations/$F1" -H "$J" -d '{"status":"resolved"}'
cap resolve-401-wrong-token -X PATCH "$B/reconciliations/$F1" -H "$J" -H 'Authorization: Bearer wrong' -d '{"status":"resolved"}'
cap resolve-400-status -X PATCH "$B/reconciliations/$F1" -H "$J" -H "$TOKEN" -d '{"status":"open"}'
cap resolve-404 -X PATCH "$B/reconciliations/$MISSING" -H "$J" -H "$TOKEN" -d '{"status":"resolved"}'
cap resolve-200 -X PATCH "$B/reconciliations/$F1" -H "$J" -H 'Authorization: bearer  dev-operator-token ' -d '{"status":"resolved","note":" Re-shipped "}'
cap resolve-200-again -X PATCH "$B/reconciliations/$F1" -H "$J" -H "$TOKEN" -d '{"status":"resolved","note":"second"}'
cap recon-200-resolved "$B/reconciliations?status=resolved"

cap unknown-path "$B/nope"
cap method-not-allowed -X PUT "$T"
cap cors-preflight -X OPTIONS "$T/$F1/dispatch" -H 'Origin: http://localhost:5173' \
  -H 'Access-Control-Request-Method: POST' -H 'Access-Control-Request-Headers: Content-Type, Authorization'
cap cors-simple "$T" -H 'Origin: http://localhost:5173'
dc exec -T postgres pg_dump -s -U fulfilment fulfilment > "$OUT/schema.sql"
curl -s http://localhost:9090/metrics > "$OUT/metrics.txt" || true

# order-service unavailable: the PaymentAuthorized is retried, then dead-lettered.
unavailable order-service
produce payment-events "$(task 12)" "$(authorized 31 "$(task 12)")"
sleep 15
psql -c "select count(*) from fulfilment_task where order_id = '$(task 12)'" > "$OUT/db/task-after-order-unavailable.txt"
available order-service

# Postgres down: readiness, a read, and an OrderCancelled dead-lettered after its retries.
dc stop postgres > /dev/null
cap_down health-ready-postgres-down "$B/health/ready"
cap_down list-500-postgres-down "$T"
cap_down health-postgres-down "$B/health"
produce order-events "$(task 5)" "$(cancelled 32 "$(task 5)")"
sleep 20
for t in payment-events-dlq order-events-dlq; do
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

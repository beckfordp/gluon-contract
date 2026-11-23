#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Captures the Scala inventory-service's contract artifacts on the laptop (gluon all-Rust
# Stage A, inventory RED track), as contracts/catalog-service/capture.sh does for catalog:
# docs, stock CRUD and its validation, order reservations (all-or-nothing, idempotent,
# released), release, the ledger, the two consumers (OrderCancelled, DispatchConfirmed,
# reconciliation flags, dead letters, unrelated types), reconciliations and operator auth,
# CORS, readiness with Postgres down, the schema, consumer groups, metrics.
# Its own compose project (Kafka on host port 19092: gluon-local holds 9092).
# From gluon's root with GITHUB_ACTOR/GITHUB_TOKEN exported, Docker running and ports
# 5432, 19092, 8080, 9090 free.
#   tests/contract/contracts/inventory-service/capture.sh [OUT]
# OUT defaults to tests/contract/contracts/inventory-service/<today>.
set -euo pipefail
GLUON="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
OUT="${1:-$GLUON/tests/contract/contracts/inventory-service/$(date +%Y%m%d)}"
cd "$GLUON/services/inventory-service"
rm -rf "$OUT"; mkdir -p "$OUT/http" "$OUT/kafka" "$OUT/db"
B=http://localhost:8080
COMPOSE="$(mktemp -d)/compose.yml"
cat > "$COMPOSE" <<'YML'
name: inventory-capture
services:
  postgres:
    image: postgres:16-alpine
    environment: {POSTGRES_DB: inventory, POSTGRES_USER: inventory, POSTGRES_PASSWORD: inventory}
    ports: ["5432:5432"]
    healthcheck: {test: ["CMD-SHELL", "pg_isready -U inventory"], interval: 2s, timeout: 5s, retries: 30}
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
  echo "- inventory-service commit: $(git rev-parse HEAD)"
  echo "- dirty: $(git status --porcelain | wc -l | tr -d ' ') files"
  echo "- captured: $(date -u +%Y-%m-%dT%H:%M:%SZ) by tests/contract/contracts/inventory-service/capture.sh"
  echo "- $(java -version 2>&1 | head -1)"; } > "$OUT/PROVENANCE.md"

# compile first: a cold `stage` can run asyncApiGenerateSpec before the classes exist.
sbt -batch clean compile stage < /dev/null
dc down -v > /dev/null 2>&1 || true
dc up -d --wait
kbin() { local tool=$1; shift; dc exec -T kafka "/opt/kafka/bin/$tool.sh" --bootstrap-server localhost:29092 "$@"; }
for t in order-events fulfilment-events order-events-dlq fulfilment-events-dlq; do
  kbin kafka-topics --create --if-not-exists --topic "$t" --partitions 1 --replication-factor 1 > /dev/null
done
KAFKA_BOOTSTRAP_SERVERS=localhost:19092 ./target/universal/stage/bin/inventory-service \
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
o() { printf '00000000-0000-4000-8000-0000000000%02d' "$1"; }   # order ids
l() { printf '00000000-0000-4000-9000-0000000000%02d' "$1"; }   # line ids
psql() { dc exec -T postgres psql -U inventory inventory -At "$@"; }
# One record, key TAB value, as its envelope (`produce TOPIC KEY VALUE`).
produce() {
  printf '%s\t%s\n' "$2" "$3" | kbin kafka-console-producer --topic "$1" \
    --property parse.key=true --property key.separator=$'\t' > /dev/null
}
envelope() {  # envelope N TYPE PAYLOAD
  printf '{"eventId":"e0000000-0000-4000-8000-0000000000%02d","eventType":"%s","timestamp":"2026-11-22T10:00:00Z","source":"capture","correlationId":"c-%s","payload":%s}' "$1" "$2" "$1" "$3"
}
cancelled() { envelope "$1" OrderCancelled "{\"orderId\":\"$2\",\"customerId\":\"7c9e6679-7425-40de-944b-e07fc1f90ae7\",\"timestamp\":\"2026-11-22T10:00:00Z\",\"reason\":\"customer\"}"; }
dispatched() { envelope "$1" DispatchConfirmed "{\"orderId\":\"$2\",\"trackingNo\":\"TRK-$1\"}"; }
ledger() { psql -c "SELECT order_id, line_no, sku, quantity, status, released_at IS NOT NULL FROM order_reservations ORDER BY order_id, line_no"; }
settle() { sleep 4; }

curl -s "$B/docs/docs.yaml" > "$OUT/openapi.yaml"
cap docs "$B/docs"
cap docs-slash "$B/docs/"
cap asyncapi-json "$B/docs/asyncapi.json"
cap asyncapi-slash "$B/docs/asyncapi/"
cap health "$B/health"
cap health-ready "$B/health/ready"

# Stock.
cap list-200-empty "$B/inventorys"
cap create-201 -X POST "$B/inventorys" -H "$J" -d '{"sku":"SKU-A","quantityAvailable":10}'
A="$(id_of create-201)"
cap create-201-second -X POST "$B/inventorys" -H "$J" -d '{"sku":"SKU-B","quantityAvailable":3}'
cap create-201-zero -X POST "$B/inventorys" -H "$J" -d '{"sku":"SKU-Z","quantityAvailable":0}'
Z="$(id_of create-201-zero)"
cap create-409-duplicate-sku -X POST "$B/inventorys" -H "$J" -d '{"sku":"SKU-A","quantityAvailable":1}'
cap create-400-sku-blank -X POST "$B/inventorys" -H "$J" -d '{"sku":" ","quantityAvailable":1}'
cap create-400-quantity-negative -X POST "$B/inventorys" -H "$J" -d '{"sku":"SKU-N","quantityAvailable":-1}'
cap create-400-body-malformed -X POST "$B/inventorys" -H "$J" -d '{"sku":'
cap create-400-body-missing-field -X POST "$B/inventorys" -H "$J" -d '{"sku":"SKU-N"}'
cap get-200 "$B/inventorys/$A"
cap get-404 "$B/inventorys/$MISSING"
cap get-400-malformed-id "$B/inventorys/not-a-uuid"
cap patch-200 -X PATCH "$B/inventorys/$A" -H "$J" -d '{"quantityAvailable":12}'
cap put-200 -X PUT "$B/inventorys/$A" -H "$J" -d '{"quantityAvailable":10}'
cap patch-400-negative -X PATCH "$B/inventorys/$A" -H "$J" -d '{"quantityAvailable":-1}'
cap patch-404 -X PATCH "$B/inventorys/$MISSING" -H "$J" -d '{"quantityAvailable":1}'
cap patch-400-body-missing-field -X PATCH "$B/inventorys/$A" -H "$J" -d '{}'
cap list-200 "$B/inventorys"
cap list-200-sku "$B/inventorys?sku=SKU-B"
cap list-200-sku-unknown "$B/inventorys?sku=SKU-NOPE"
cap delete-204 -X DELETE "$B/inventorys/$Z"
cap delete-404 -X DELETE "$B/inventorys/$Z"

# Reservations.
R="$B/inventorys/order-reservations"
reserve() { local name=$1 body=$2; cap "$name" -X POST "$R" -H "$J" -d "$body"; }
reserve reserve-201 "{\"orderId\":\"$(o 1)\",\"items\":[{\"orderItemId\":\"$(l 1)\",\"sku\":\"SKU-A\",\"quantity\":4},{\"orderItemId\":\"$(l 2)\",\"sku\":\"SKU-B\",\"quantity\":1}]}"
cap stock-after-reserve "$B/inventorys"
reserve reserve-201-repeat-other-lines "{\"orderId\":\"$(o 1)\",\"items\":[{\"orderItemId\":\"$(l 9)\",\"sku\":\"SKU-A\",\"quantity\":1}]}"
cap stock-after-repeat "$B/inventorys"
reserve reserve-409-insufficient "{\"orderId\":\"$(o 2)\",\"items\":[{\"orderItemId\":\"$(l 3)\",\"sku\":\"SKU-B\",\"quantity\":1},{\"orderItemId\":\"$(l 4)\",\"sku\":\"SKU-A\",\"quantity\":7}]}"
reserve reserve-409-summed-demand "{\"orderId\":\"$(o 2)\",\"items\":[{\"orderItemId\":\"$(l 3)\",\"sku\":\"SKU-B\",\"quantity\":1},{\"orderItemId\":\"$(l 4)\",\"sku\":\"SKU-B\",\"quantity\":2}]}"
reserve reserve-409-unknown-sku "{\"orderId\":\"$(o 3)\",\"items\":[{\"orderItemId\":\"$(l 5)\",\"sku\":\"SKU-NOPE\",\"quantity\":1},{\"orderItemId\":\"$(l 6)\",\"sku\":\"SKU-A\",\"quantity\":99}]}"
cap stock-after-rejections "$B/inventorys"
reserve reserve-400-order-id "{\"orderId\":\"nope\",\"items\":[{\"orderItemId\":\"$(l 1)\",\"sku\":\"SKU-A\",\"quantity\":1}]}"
reserve reserve-400-items-empty "{\"orderId\":\"$(o 4)\",\"items\":[]}"
reserve reserve-400-quantity-zero "{\"orderId\":\"$(o 4)\",\"items\":[{\"orderItemId\":\"$(l 1)\",\"sku\":\"SKU-A\",\"quantity\":0}]}"
reserve reserve-400-item-id "{\"orderId\":\"$(o 4)\",\"items\":[{\"orderItemId\":\"x\",\"sku\":\"SKU-A\",\"quantity\":1}]}"
reserve reserve-400-duplicate-item "{\"orderId\":\"$(o 4)\",\"items\":[{\"orderItemId\":\"$(l 1)\",\"sku\":\"SKU-A\",\"quantity\":1},{\"orderItemId\":\"$(l 1)\",\"sku\":\"SKU-B\",\"quantity\":1}]}"
reserve reserve-400-body-malformed '{"orderId":'
cap ledger-200 "$R"
cap ledger-200-order "$R?orderId=$(o 1)"
cap ledger-200-status "$R?status=active"
cap ledger-400-status "$R?status=gone"
cap ledger-400-order-id "$R?orderId=nope"
cap release-204 -X POST "$R/$(o 1)/release"
cap release-204-again -X POST "$R/$(o 1)/release"
cap release-204-unknown -X POST "$R/$MISSING/release"
cap release-204-not-uuid -X POST "$R/nope/release"
cap stock-after-release "$B/inventorys"
reserve reserve-409-released "{\"orderId\":\"$(o 1)\",\"items\":[{\"orderItemId\":\"$(l 1)\",\"sku\":\"SKU-A\",\"quantity\":4}]}"
cap ledger-200-released "$R?status=released"

# Consumers. 5: cancelled → released. 6: dispatched → shipped, then cancelled → flag.
# 7: released, then dispatched → flag. 8: dispatched twice. 9: dispatched, never reserved.
for n in 5 6 7 8; do
  reserve "reserve-201-order-$n" "{\"orderId\":\"$(o $n)\",\"items\":[{\"orderItemId\":\"$(l $((n+10)))\",\"sku\":\"SKU-A\",\"quantity\":1}]}"
done
cap stock-before-events "$B/inventorys"
produce order-events "$(o 5)" "$(cancelled 1 "$(o 5)")"
produce fulfilment-events "$(o 6)" "$(dispatched 2 "$(o 6)")"
cap release-204-order-7 -X POST "$R/$(o 7)/release"
produce fulfilment-events "$(o 7)" "$(dispatched 3 "$(o 7)")"
produce fulfilment-events "$(o 8)" "$(dispatched 4 "$(o 8)")"
produce fulfilment-events "$(o 8)" "$(dispatched 5 "$(o 8)")"
produce fulfilment-events "$(o 9)" "$(dispatched 6 "$(o 9)")"
settle
produce order-events "$(o 6)" "$(cancelled 7 "$(o 6)")"
produce order-events k-bad '{not json'
produce order-events k-unrelated "$(envelope 8 OrderPlaced '{"orderId":"x"}')"
produce order-events k-bad-id "$(cancelled 9 nope)"
produce order-events k-bad-payload "$(envelope 10 OrderCancelled '{"customerId":"c"}')"
produce fulfilment-events k-bad '{not json'
produce fulfilment-events k-unrelated "$(envelope 11 PickStarted '{"orderId":"x"}')"
produce fulfilment-events k-bad-id "$(dispatched 12 nope)"
settle
cap stock-after-events "$B/inventorys"
ledger > "$OUT/db/ledger.txt"
psql -c "SELECT order_id, reason, status FROM inventory_reconciliation ORDER BY order_id" > "$OUT/db/reconciliation.txt"
for t in order-events-dlq fulfilment-events-dlq; do
  kbin kafka-console-consumer --topic "$t" --from-beginning --timeout-ms 5000 \
    --property print.key=true --property print.headers=true 2> /dev/null > "$OUT/kafka/$t.txt" || true
done
kbin kafka-consumer-groups --describe --all-groups 2> /dev/null \
  | awk 'NF {print $1, $2, $3, $4, $5}' | sort > "$OUT/kafka/consumer-groups.txt" || true

# Reconciliations.
TOKEN='Authorization: Bearer dev-operator-token'
cap recon-200 "$B/reconciliations"
cap recon-200-open "$B/reconciliations?status=open"
cap recon-200-order "$B/reconciliations?orderId=$(o 6)"
cap recon-200-order-not-uuid "$B/reconciliations?orderId=nope"
cap recon-400-status "$B/reconciliations?status=closed"
cap resolve-401-no-token -X PATCH "$B/reconciliations/$(o 6)" -H "$J" -d '{"status":"resolved"}'
cap resolve-401-wrong-token -X PATCH "$B/reconciliations/$(o 6)" -H "$J" -H 'Authorization: Bearer wrong' -d '{"status":"resolved"}'
cap resolve-400-status -X PATCH "$B/reconciliations/$(o 6)" -H "$J" -H "$TOKEN" -d '{"status":"open"}'
cap resolve-404 -X PATCH "$B/reconciliations/$MISSING" -H "$J" -H "$TOKEN" -d '{"status":"resolved"}'
cap resolve-400-id "$B/reconciliations/nope" -X PATCH -H "$J" -H "$TOKEN" -d '{"status":"resolved"}'
cap resolve-200 -X PATCH "$B/reconciliations/$(o 6)" -H "$J" -H "$TOKEN" -d '{"status":"resolved","note":"Checked stock"}'
cap resolve-200-again -X PATCH "$B/reconciliations/$(o 6)" -H "$J" -H 'Authorization: bearer  dev-operator-token ' -d '{"status":"resolved","note":"second"}'
cap recon-200-resolved "$B/reconciliations?status=resolved"

cap unknown-path "$B/nope"
cap method-not-allowed -X DELETE "$B/inventorys"
cap cors-preflight -X OPTIONS "$B/inventorys" -H 'Origin: http://localhost:5173' \
  -H 'Access-Control-Request-Method: PATCH' -H 'Access-Control-Request-Headers: Content-Type'
cap cors-simple "$B/inventorys" -H 'Origin: http://localhost:5173'
dc exec -T postgres pg_dump -s -U inventory inventory > "$OUT/schema.sql"
curl -s http://localhost:9090/metrics > "$OUT/metrics.txt" || true

dc stop postgres > /dev/null
cap_down health-ready-postgres-down "$B/health/ready"
cap_down get-500-postgres-down "$B/inventorys/$MISSING"
cap_down health-postgres-down "$B/health"
# Laptop paths out of the JVM's warnings once it has stopped, as the older capture
# scripts do (gluon bin/sandbox-export's CAPTURE_EDITS; its export refuses them).
kill $SVC 2>/dev/null || true
wait $SVC 2>/dev/null || true
sed -i '' -e "s#$GLUON#/Users/<user>/<path-to>/gluon#g" -e "s#$HOME#/Users/<user>#g" "$OUT/stdout.log"
echo "captured: $OUT"

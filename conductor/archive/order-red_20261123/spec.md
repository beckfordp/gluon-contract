# Spec — order-service RED (gluon all-Rust Stage A)

## Overview
Before order-service-rs is ported, the harness must judge it: the Scala service's
capture, its profile (Postgres, Redis, Kafka, and stubs for inventory-service and
payment-service), ORD F and D rows in `docs/behaviours.md`, and checks in the
`functional` and `docs` groups, every one seen red against the skeleton.

## Functional requirements
1. `contracts/order-service/<date>/` captured by its committed `capture.sh`; inventory
   and payment are the harness's own stubs (`capture_stubs.py`), answering as the
   profile says, so the capture and the checks see the same callees.
2. Profile: Postgres, Redis (order history), Kafka (`payment-events`,
   `fulfilment-events` and their `-dlq`), calls inventory-service and payment-service;
   their stubs answer writes from the request (a reserve, a release, an authorize; a
   SKU or method chosen by the check gets a 409 / 402 / 404).
3. Rows: ORD-F (checkout: validated, reserved, authorized, saved `authorized`; each
   failure's status and body and the release it makes; get, history (cached),
   admin list; cancel by customer or operator with `OrderCancelled` and its audit,
   idempotent, else 409; delete; `payment-events` and `fulfilment-events` move the
   status and write `OrderConfirmed` / `OrderPaymentFailed` / `OrderCancelled`;
   rejected transitions flag reconciliation; records it can't act on are skipped;
   reconciliations listed and resolved by an operator token; readiness; CORS) and
   ORD-D1/D2.
4. Checks: `checks/test_order_functional.py`, `checks/test_order_events_functional.py`,
   `checks/test_order_docs.py`.

## Acceptance criteria
CI green; `bin/verify-port order-service --only build contract --group functional
--expect-red "answered 404"` and `--group docs --expect-red "answered 404"` PASS against
the skeleton; evidence in gluon `docs/ports/evidence/order-service/`.

## Out of scope
Wire rows (Debezium routing, trace headers, metrics, logs); the port itself.

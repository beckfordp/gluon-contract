# Spec — inventory-service RED (gluon all-Rust Stage A)

## Overview
Before inventory-service-rs is ported, the harness must judge it: the Scala service's
capture, its profile (Postgres and Kafka), INVENTORY F and D rows in `docs/behaviours.md`,
and checks in `functional` and `docs` groups, every one seen red against the skeleton.

## Functional requirements
1. `contracts/inventory-service/<date>/` captured by its committed `capture.sh`.
2. Profile: Postgres and Kafka (`order-events`, `fulfilment-events` and their `-dlq`), no
   Redis, no calls.
3. Rows: INVENTORY-F (stock create/get/update/delete/list and their validation; order
   reservations all-or-nothing, idempotent per order, released → 409; release always
   204; the ledger and its filters; OrderCancelled releases, after dispatch flags
   reconciliation; DispatchConfirmed ships, after release flags; bad records
   dead-lettered, unrelated types skipped; reconciliations listed and resolved by an
   operator token; readiness on Postgres; CORS) and INVENTORY-D1/D2.
4. Checks: `checks/test_inventory_functional.py`, `checks/test_inventory_events_functional.py`,
   `checks/test_inventory_docs.py`.

## Acceptance criteria
CI green; `bin/verify-port inventory-service --only build contract --group functional
--expect-red "answered 404"` and `--group docs --expect-red "answered 404"` PASS against
the skeleton; evidence in gluon `docs/ports/evidence/inventory-service/`.

## Out of scope
Wire rows; the port itself.

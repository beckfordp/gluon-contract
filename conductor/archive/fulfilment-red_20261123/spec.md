# Spec — fulfilment-service RED (gluon all-Rust Stage A)

## Overview
Before fulfilment-service-rs is ported, the harness must judge it: the Scala service's
capture, its profile (Postgres, Kafka, and a stub for order-service), FUL F and D rows in
`docs/behaviours.md`, and checks in the `functional` and `docs` groups, every one seen
red against the skeleton.

## Functional requirements
1. `contracts/fulfilment-service/<date>/` captured by its committed `capture.sh`;
   order-service is the harness's own stub (`capture_stubs.py`), answering as its
   profile says, so the capture and the checks see the same callee.
2. Profile: Postgres, Kafka (`payment-events`, `order-events` and their `-dlq`), the
   simulation route on (gluon-local's values), calls order-service; its stub answers
   `GET /orders/{id}` for ids the checks mark (found; found without a shipping address),
   404 otherwise; `HttpStub.answering_gets` lets a check make it unavailable.
3. Rows: FUL-F (PaymentAuthorized creates a PENDING task from the order's snapshot,
   idempotent; an unknown order or one without an address skipped; order-service failing
   dead-letters; records it can't act on skipped on `payment-events`, dead-lettered on
   `order-events`; the list and its state filter; start-picking, pack, dispatch, fail and
   their 404/409/400s; dispatch and fail write `DispatchConfirmed` / `DispatchFailed`;
   simulate-next; OrderCancelled cancels an undispatched task, flags one dispatched;
   reconciliations listed and resolved by an operator token; readiness; CORS) and
   FUL-D1/D2.
4. Checks: `checks/test_fulfilment_functional.py`,
   `checks/test_fulfilment_events_functional.py`, `checks/test_fulfilment_docs.py`.

## Acceptance criteria
CI green; `bin/verify-port fulfilment-service --only build contract --group functional
--expect-red "answered 404"` and `--group docs --expect-red "answered 404"` PASS against
the skeleton; evidence in gluon `docs/ports/evidence/fulfilment-service/`.

## Out of scope
Wire rows (Debezium routing, trace headers, metrics, logs); the port itself.

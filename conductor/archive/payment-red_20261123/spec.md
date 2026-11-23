# Spec — payment-service RED (gluon all-Rust Stage A)

## Overview
Before payment-service-rs is ported, the harness must judge it: the Scala service's
capture, its profile (Postgres and Kafka), PAY F and D rows in `docs/behaviours.md`,
and checks in `functional` and `docs` groups, every one seen red against the skeleton.

## Functional requirements
1. `contracts/payment-service/<date>/` captured by its committed `capture.sh`.
2. Profile: Postgres and Kafka (`order-events`, `fulfilment-events` and their `-dlq`), no
   Redis, no calls.
3. Rows: PAY-F (payment methods: card and address validation, tokenized, never the PAN;
   payments create/get/delete; authorize: approved with a hold and `PaymentAuthorized`
   in the outbox, declined 402 with nothing written, replayed per order, 409 on a
   different amount/method; DispatchConfirmed captures (`PaymentCaptured`) or, declined,
   fails (`PaymentFailed`); DispatchFailed and OrderCancelled void; races flag
   reconciliation; bad records dead-lettered, unrelated types skipped; the operator's
   expire (`PaymentAuthorizationExpired`); reconciliations listed and resolved by an
   operator token; readiness on Postgres; CORS) and PAY-D1/D2.
4. Checks: `checks/test_payment_functional.py`, `checks/test_payment_events_functional.py`,
   `checks/test_payment_docs.py`.

## Acceptance criteria
CI green; `bin/verify-port payment-service --only build contract --group functional
--expect-red "answered 404"` and `--group docs --expect-red "answered 404"` PASS against
the skeleton; evidence in gluon `docs/ports/evidence/payment-service/`.

## Out of scope
Wire rows (Debezium routing, the envelope's trace headers); the port itself.

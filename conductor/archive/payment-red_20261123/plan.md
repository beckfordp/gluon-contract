# Plan — payment-service RED (gluon all-Rust Stage A)

Spec: [spec.md](./spec.md).

## Phase 1: Capture and profile
- [x] Task 1.1: capture (`contracts/payment-service/capture.sh`) `ce6dbbc` (own compose project, Kafka on 19092, as inventory's)
- [x] Task 1.2: payment-service profile (Postgres + Kafka; `settings` for gluon-local's `PAYMENT_EXPIRY_SWEEP_INTERVAL=5s`) `d2bab57`

## Phase 2: Rows and checks
- [x] Task 2.1: PAY-F1–F18 and PAY-D1–D2 rows `d2bab57`
- [x] Task 2.2: functional (29) and docs (2) checks `d2bab57`; on Scala 31/31; against the skeleton (payment-service-rs `417ae9b`) every check red for "answered 404"
- [x] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): `bin/verify-port payment-service --only build contract --group functional|docs --expect-red "answered 404"` PASS (gluon `docs/ports/evidence/payment-service/`); CI 483 passed, 95.31%

## Archive (2026-11-23)

Reviewed: no High/Medium. Outbox rows read from the service's own database (the `db`
fixture, as user-service's outbox checks); consumer checks wait on the group's committed
offset (`payment_support.sent`). The CORS check first had a read of the store, which
Scala answered 500 right after the readiness check's Postgres restart: it now reads a
malformed id (400, no store). Found in the capture: Scala's fulfilment consumer
dead-letters any eventType but its two (PAY-F14), where its order-events consumer and
inventory skip them. A DispatchConfirmed without `items` is poison although the AsyncAPI
schema doesn't require it.

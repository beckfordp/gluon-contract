# Plan — fulfilment-service RED (gluon all-Rust Stage A)

Spec: [spec.md](./spec.md).

## Phase 1: Capture and profile
- [x] Task 1.1: fulfilment-service profile, order-service's stub lookup, `HttpStub.answering_gets` (unit tests first: 5 red) `8420c27`
- [x] Task 1.2: capture (`contracts/fulfilment-service/capture.sh`, `capture_stubs.py`) `39a06ce` (own compose project, Kafka on 19092; order-service is the harness's stub)

## Phase 2: Rows and checks
- [x] Task 2.1: FUL-F1–F15 and FUL-D1–D2 rows `5cb9d35`
- [x] Task 2.2: functional (20) and docs (2) checks `5cb9d35`; on Scala 22/22; against the skeleton (fulfilment-service-rs `ddb700c`) every check red for "answered 404"
- [x] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): `bin/verify-port fulfilment-service --only build contract --group functional|docs --expect-red "answered 404"` PASS (gluon `docs/ports/evidence/fulfilment-service/`); CI 492 passed, 95%

## Archive (2026-11-23)

Reviewed: no High/Medium. Found in the capture: the `answering_gets` context must be held
(a dropped one restores the stub's own answer, so the first capture's order-service never
went down); order-service failing opens Scala's order-client breaker (five failures,
30 s), so FUL-F3's check waits for lookups to work again before the next; the
`payment-events` consumer skips what it can't decode while the `order-events` one
dead-letters it; simulate-next with `forceFailure` and a blank reason is a 500 on Scala
(its `InvalidRequest` has no error variant on that route), not catalogued.

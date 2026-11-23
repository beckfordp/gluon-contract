# Plan — order-service RED (gluon all-Rust Stage A)

Spec: [spec.md](./spec.md).

## Phase 1: Capture and profile
- [x] Task 1.1: order-service profile and its stubs' write answers (unit tests first: 4 red) `83bf7d2`
- [x] Task 1.2: capture (`contracts/order-service/capture.sh`, `capture_stubs.py`) `47902e7` (own compose project, Kafka on 19092; the callees are the harness's stubs)

## Phase 2: Rows and checks
- [x] Task 2.1: ORDER-F1–F18 and ORDER-D1–D2 rows `9a788e8`
- [x] Task 2.2: functional (42) and docs (2) checks `9a788e8`; on Scala 43/44, ORDER-F6's Redis-down check red by design (Scala's client hangs; gluon decision A13); against the skeleton (order-service-rs) every check red for "answered 404"
- [x] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): `bin/verify-port order-service --only build contract --group functional|docs --expect-red "answered 404"` PASS (gluon `docs/ports/evidence/order-service/`); CI 488 passed, 95.33%

## Archive (2026-11-23)

Reviewed: no High/Medium. A callee unavailable is per path (`HttpStub.answering_writes`,
unit test red first), not a FIFO script: scripting a run of 503s tripped Scala's breaker
(five failures, 30 s) for the checks after it. Checks find their order's calls by orderId
in the stub's requests (the stubs are session-wide). Found in the capture: a
checkout's 201 lists the lines as sent, `GET` by SKU; undecodable records and payloads
are skipped, only a failure to store is dead-lettered (unlike payment's consumers); a
release failing after DispatchFailed flags with the client's message, so the check holds
the prefix only.

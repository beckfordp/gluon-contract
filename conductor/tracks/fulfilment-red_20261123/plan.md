# Plan — fulfilment-service RED (gluon all-Rust Stage A)

Spec: [spec.md](./spec.md).

## Phase 1: Capture and profile
- [ ] Task 1.1: fulfilment-service profile, order-service's stub lookup, `HttpStub.answering_gets` (unit tests first)
- [ ] Task 1.2: capture (`contracts/fulfilment-service/capture.sh`, `capture_stubs.py`)

## Phase 2: Rows and checks
- [ ] Task 2.1: FUL-F and FUL-D rows
- [ ] Task 2.2: functional and docs checks; on Scala green; against the skeleton every check red for "answered 404"
- [ ] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): `bin/verify-port fulfilment-service --only build contract --group functional|docs --expect-red "answered 404"` PASS (gluon `docs/ports/evidence/fulfilment-service/`); CI green

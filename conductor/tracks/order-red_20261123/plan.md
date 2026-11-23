# Plan — order-service RED (gluon all-Rust Stage A)

Spec: [spec.md](./spec.md).

## Phase 1: Capture and profile
- [ ] Task 1.1: order-service profile and its stubs' write answers (unit tests first)
- [ ] Task 1.2: capture (`contracts/order-service/capture.sh`, `capture_stubs.py`)

## Phase 2: Rows and checks
- [ ] Task 2.1: ORD-F and ORD-D rows
- [ ] Task 2.2: functional and docs checks; on Scala all green; against the skeleton every check red for "answered 404"
- [ ] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): `bin/verify-port order-service --only build contract --group functional|docs --expect-red "answered 404"`

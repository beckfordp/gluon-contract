# Plan — inventory-service RED (gluon all-Rust Stage A)

Spec: [spec.md](./spec.md).

## Phase 1: Capture and profile
- [ ] Task 1.1: capture (`contracts/inventory-service/capture.sh`)
- [ ] Task 1.2: inventory-service profile (Postgres + Kafka)

## Phase 2: Rows and checks
- [ ] Task 2.1: INVENTORY-F and INVENTORY-D rows
- [ ] Task 2.2: functional and docs checks; against Scala, then the skeleton (red for "answered 404")
- [ ] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): `bin/verify-port inventory-service --only build contract --group functional|docs --expect-red "answered 404"`

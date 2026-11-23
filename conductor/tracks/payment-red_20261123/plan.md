# Plan — payment-service RED (gluon all-Rust Stage A)

Spec: [spec.md](./spec.md).

## Phase 1: Capture and profile
- [ ] Task 1.1: capture (`contracts/payment-service/capture.sh`)
- [ ] Task 1.2: payment-service profile (Postgres + Kafka)

## Phase 2: Rows and checks
- [ ] Task 2.1: PAY-F and PAY-D rows
- [ ] Task 2.2: functional and docs checks; green on Scala; red against the skeleton for "answered 404"
- [ ] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): `bin/verify-port payment-service --only build contract --group functional|docs --expect-red "answered 404"` PASS; CI green

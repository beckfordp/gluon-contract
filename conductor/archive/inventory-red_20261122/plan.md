# Plan — inventory-service RED (gluon all-Rust Stage A)

Spec: [spec.md](./spec.md).

## Phase 1: Capture and profile
- [x] Task 1.1: capture (`contracts/inventory-service/capture.sh`) `86e6227` (own compose project, Kafka on 19092; `clean compile stage` against the AsyncAPI race)
- [x] Task 1.2: inventory-service profile (Postgres + Kafka) `f5e1129`

## Phase 2: Rows and checks
- [x] Task 2.1: INV-F1–F18 and INV-D1–D2 rows `f5e1129`
- [x] Task 2.2: functional (31) and docs (2) checks `f5e1129`, `e4e4e9e`; on Scala 33/33; against the skeleton (inventory-service-rs `4169f20`) every check red for "answered 404"
- [x] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): `bin/verify-port inventory-service --only build contract --group functional|docs --expect-red "answered 404"` PASS (gluon `docs/ports/evidence/inventory-service/`); CI 481 passed, 95.30%

## Archive (2026-11-22)

Reviewed: no High/Medium. Consumer checks wait on the group's committed offset, not a
sleep (`inventory_support.sent`); each starts with a REST call, so a skeleton is red
for its 404. INV-F18 first had the preflight first, which a skeleton answers 200
without CORS headers: reordered (`e4e4e9e`).

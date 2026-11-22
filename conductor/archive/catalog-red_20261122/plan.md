# Plan — catalog-service RED (gluon all-Rust Stage A)

Spec: [spec.md](./spec.md).

## Phase 1: Capture and profile
- [x] Task 1.1: capture (`contracts/catalog-service/capture.sh`) `6fbd68b`
- [x] Task 1.2: catalog-service profile (Postgres + Redis) `33e172a`

## Phase 2: Rows and checks
- [x] Task 2.1: CATALOG-F1–F10 and CATALOG-D1–D2 rows `33e172a`
- [x] Task 2.2: functional (18) and docs (2) checks `33e172a`; on Scala 18/20, F9 red (its list hangs with Redis down, A10) and D2 red (no AsyncAPI, A6) by design; against the skeleton every check red for "answered 404"
- [x] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): `bin/verify-port catalog-service --only build contract --group functional|docs --expect-red "answered 404"` PASS (gluon `docs/ports/evidence/catalog-service/`); CI 480 passed, 95.30%; cart, user, notification contracts still MET

## Archive (2026-11-22)

Reviewed: no High/Medium. `call`, `answered`, `probe` moved to `checks/support.py` (the
shared-helper rule then caught notification_support's and test_user_rest's `call`:
imported / renamed `send`). The cache check's red against a non-caching build is seen
in the GREEN track (it needs the port).

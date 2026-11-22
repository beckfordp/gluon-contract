# Plan — cart-service RED (gluon all-Rust Stage A)

Spec: [spec.md](./spec.md).

## Phase 1: Harness and capture

- [x] Task 1.1: capture (`contracts/cart-service/capture.sh`) `88d7924`
- [x] Task 1.2: throwaway Redis, `ServiceProfile.redis`, `REDIS_URI`, Postgres-less profiles (tests red first) `fa1c27c`
- [x] Task 1.3: cart-service profile `fa1c27c`

## Phase 2: Rows and checks

- [x] Task 2.1: CART-F1–F10 and CART-D1–D2 rows `db92d68`
- [x] Task 2.2: functional (16) and docs (2) checks `db92d68`, `398a342`; against Scala: F and D1 green, D2 red (no AsyncAPI, decision A6); against the skeleton every check red for "answered 404"
- [x] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): `bin/verify-port cart-service --only build contract --group functional|docs --expect-red "answered 404"` PASS (gluon `docs/ports/evidence/cart-service/`); CI 479 passed, 95.30%

## Archive (2026-11-22)

Reviewed: no High/Medium. Found while writing: with Redis refusing connections the
Scala service doesn't answer readiness or reads at all (the capture's 503/500 came via
Docker's port proxy), so CART-F9 asks "not 200 within the probe's 1 s" (decision A7);
tests that used cart-service as the unprofiled example now use basket-/catalog-service.

# Project Tracks

This file tracks all major tracks for the project.

---

## Tracks


---

## Backlog

Title-only placeholders for future tracks — not yet detailed (no spec/plan, no linked
folder), so `/conductor:implement` cannot pick these up by accident. Source of truth for
scope: gluon `plans/rust-port/user-service/plan.md` (ADR 0028),
`plans/rust-port/notification-service/plan.md` (ADR 0029) and `TECHNICAL_DEBT.md`.
One track per PLAN item (or TD group), worked in order, each ending with a review. For
an RPN item shared with notification-service-rs, this repo's track is the check group,
written red before the Rust track turns it green. When ready, run
`/conductor:newTrack <title>`.


CI:
- GitHub Actions green on ubuntu + macOS (unparked 2026-11-11: work is on main only, red CI hides real failures): Ubuntu `CONTRACT_PG_BIN`, gluon files for 4 unit tests (incl. `test_env_contract`'s gluon-local values), uv-managed Python on macOS
- Shellcheck in CI (TD-38, this repo's part): `scripts/*.sh` linted by `ci.sh` and GitHub Actions; pinned shellcheck in gluon `bin/sandbox-setup`

catalog-service:
- Catalog contract catch-up: re-capture catalog-service from the Scala reference (replaces `20261122`); functional checks from the `contract-deltas.md` of catalog-service tracks `catalog-copy-media_20261209`, `seed-copy-media_20261209`, `catalog-retire_20261209`, `catalog-operator-token_20261209`, `catalog-search_20261209` (copy/media fields, unique SKU 409, write invalidation, `status` + list filter, operator token 401 incl. ordering, CORS `Authorization`, `q` search); writes send the token; fix the 5 pre-existing red catalog checks

notification-service check groups (sandbox, after RPN-8):
- RPN-9: Kafka fixtures — produce with key and headers (incl. null values), an order-service stub beside the user stub (a TD-44 profile stub), a DLQ reader, consumer-group offsets
- RPN-10: `user-events` checks red — welcome email, duplicate eventId, unrelated type, undecodable envelope and payload → DLQ, null value skipped
- RPN-11: audited-send checks red — claim, mark sent / failed / unresolved, no resend of sent or unresolved, pending/failed retried
- RPN-12: recipient-resolution checks red — customer, guest fallback, user 400 → guest, unknown customer, unknown order
- RPN-13: transient-lookup-failure checks red — HTTP retry inside processing retry, breaker opening, row failed, record dead-lettered
- RPN-14: `order-events` checks red — confirmed, payment failed, cancelled with each reason
- RPN-15: `payment-events` and `fulfilment-events` checks red — captured, failed, unknown order; dispatched, dispatch failed, missing items → DLQ
- RPN-16: notification traces checks red — consume span on `traceparent`, lookup client spans, `/emails` server span
- RPN-17: notification metrics checks red — HTTP server and client, email journey, event age, lag, DLQ, stream restarts, breaker
- RPN-18: notification logs checks red — field order, message catalogue, outcome fields
- RPN-19: notification OpenAPI checks red — `/emails` and health in tapir's shape, Swagger UI paths
- RPN-20: notification AsyncAPI checks red — JSON (receive channels, payload schemas) and HTML

Laptop:
- RUST-5.4: (laptop) Cluster mode with the Rust service deployed — REST group against gluon-local, the real `user-events` topic


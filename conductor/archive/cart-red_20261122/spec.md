# Spec — cart-service RED (gluon all-Rust Stage A)

## Overview
Before cart-service-rs is ported, the harness must judge it: the Scala service's
capture, a profile (Redis, no Postgres use), CART F and D rows in `docs/behaviours.md`,
and checks in `functional` and `docs` groups, every one seen red against the generated
skeleton.

## Functional requirements
1. `contracts/cart-service/<date>/` captured by its committed `capture.sh`.
2. Harness: `ServiceProfile.redis` starts a throwaway `redis-server`; the env contract
   sets `REDIS_URI`; a check can stop and restart it.
3. Rows: CART-F (what gshop, the suite and readiness rely on: create, get, add/increment,
   limits and validation, remove, delete, 404s, readiness follows Redis, carts expire)
   and CART-D1/D2 (Swagger at `/docs/`, AsyncAPI JSON + page).
4. Checks: `checks/test_cart_functional.py`, `checks/test_cart_docs.py`, one kind each.

## Acceptance criteria
Unit + integration tests red first; CI green; `bin/verify-port cart-service --only
build contract --group functional --expect-red …` and `--group docs --expect-red
"answered 404"` PASS against the skeleton; evidence in gluon
`docs/ports/evidence/cart-service/`.

## Out of scope
Wire rows (byte-for-byte; out of the bar); the port itself (cart-service-rs GREEN).

# Spec — catalog-service RED (gluon all-Rust Stage A)

## Overview
Before catalog-service-rs is ported, the harness must judge it: the Scala service's
capture, its profile (Postgres and Redis), CATALOG F and D rows in `docs/behaviours.md`,
and checks in `functional` and `docs` groups, every one seen red against the skeleton.

## Functional requirements
1. `contracts/catalog-service/<date>/` captured by its committed `capture.sh`.
2. Profile: Postgres and Redis (`REDIS_URI`), no Kafka, no calls.
3. Rows: CATALOG-F (create and its validation, get, PATCH/PUT update, delete, the paged
   list newest first with `X-Total-Count` and its limits, the list cached per page with
   TTL-only freshness, Redis down falls back to Postgres, readiness on Postgres only,
   CORS for gshop) and CATALOG-D1/D2.
4. Checks: `checks/test_catalog_functional.py`, `checks/test_catalog_docs.py`.

## Acceptance criteria
CI green; `bin/verify-port catalog-service --only build contract --group functional
--expect-red "answered 404"` and `--group docs --expect-red "answered 404"` PASS against
the skeleton; the cache check seen red against a build that doesn't cache; evidence in
gluon `docs/ports/evidence/catalog-service/`.

## Out of scope
Wire rows; the port itself.

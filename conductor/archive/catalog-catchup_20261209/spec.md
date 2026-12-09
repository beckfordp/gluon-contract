# Spec — catalog contract catch-up (gluon ADM-12..18)

## Overview
Scala catalog-service gained copy/media fields, a unique SKU, write-invalidated list
cache, retire (`status`), an operator token on writes and `q` search (its tracks'
`contract-deltas.md`: `catalog-copy-media_20261209`, `seed-copy-media_20261209`,
`catalog-retire_20261209`, `catalog-operator-token_20261209`,
`catalog-search_20261209`). The harness still judges the 2026-11-22 contract: 5 checks
red against Scala. Bring capture, rows and checks up to the Scala reference so the Rust
catch-up has a red bar to turn green.

## Functional requirements
1. `capture.sh` captures the new behaviour (token on writes; 401s; copy/media; 409;
   status/retire; `q`; generation cache keys; CORS `Authorization`) into
   `contracts/catalog-service/20261209/`, replacing `20261122`.
2. Rows in `docs/behaviours.md`: F1 (409 on used SKU), F4 (copy/media, full replace,
   status unchanged when omitted), F6 (summary without `longDescription`), F8
   (generation-keyed cache, invalidated on write), F10 (`Authorization` allowed); new
   F11 operator token (401 before 400/404/409; reads open), F12 copy/media rules, F13
   retire + `status` filter, F14 `q` search. D1 against the new `openapi.yaml`.
3. Checks: writes send `Authorization: Bearer dev-operator-token` (the services' local
   default; cluster mode runs against gluon-local's default); checks for every new or
   changed row.

## Acceptance criteria
CI green (`scripts/ci.sh`); every catalog check green against the Scala service;
against the current catalog-service-rs the new/changed checks red, the rest green.

## Out of scope
Wire rows; the Rust port (catalog-service-rs track).

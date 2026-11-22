# Spec — harness stubs answer writes (gluon all-Rust Stage A P0.3)

## Overview
order-service POSTs to payment-service and inventory-service; fulfilment-service and
others write too. The harness's HTTP stubs answered GETs only.

## Functional requirements
1. `HttpStub(answer, writes=...)`: POST, PUT, PATCH and DELETE are recorded (with their
   body) and answered by `writes(method, path, body)` → (status, JSON) or None (404).
2. Scripted behaviours (Status, Delay, Hang, Reset) apply to writes as to GETs.
3. `ServiceProfile.writes`; the harness builds each stub with its profile's.

## Acceptance criteria
Unit tests red first; `scripts/ci.sh` green; GETs answer exactly as before.

## Out of scope
The answers of particular services (their RED tracks).

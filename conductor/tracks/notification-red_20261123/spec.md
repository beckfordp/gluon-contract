# Spec — notification-service RED (gluon all-Rust Stage A)

## Overview
notification-service-rs consumes user-events only. Before the rest is ported, the harness
must judge its order-, payment- and fulfilment-events consumers and its docs: NOTIF-F16–F34
checks and NOTIF-D1/D2 rows and checks, every one seen red against today's build.

## Functional requirements
1. The capture's callees (`stub.py`'s users and orders: found, 404, 400 for a malformed
   id, 500 always) answered by the harness's user- and order-service stubs for the topic
   modules (`HttpStub.answering_gets`).
2. Checks, the capture's records replayed per topic (`notification_scenarios`):
   `checks/test_notification_fulfilment_events_functional.py` (F31–F34),
   `checks/test_notification_order_events_functional.py` (F16–F25; ev 19 redelivered for
   F22; after F25 waits until lookups work again),
   `checks/test_notification_payment_events_functional.py` (F26–F30),
   `checks/test_notification_docs.py` (D1 Swagger UI + OpenAPI ops, D2 AsyncAPI channels).
3. Rows: NOTIF-D1/D2 added; F31 says what the capture shows (the tracking number; the
   items are decoded, not listed in the body).

## Acceptance criteria
On Scala every new check green (`scala-reference.txt`); CI green; `bin/verify-port
notification-service --only build contract --group functional --expect-red "not yet
implemented"` limited to the new modules and `--group docs --expect-red "answered 404"`
PASS against notification-service-rs `9e9db81`; evidence in gluon
`docs/ports/evidence/notification-service/`.

## Out of scope
Wire rows W15–W23; the port itself.

# Behaviour catalogue

What each service does, as behaviours a port must meet, in two layers met in order
(gluon all-Rust prep P5; RPN-11 retro actions 1-3):

- **Functional** (`<PREFIX>-F<n>`): what a caller or consumer can observe — a
  response's status and meaning, a state change, an event emitted and what it means —
  not its bytes. Good enough for the acceptance suite to pass: the bar of the all-Rust
  session. Source: an acceptance scenario (`@US-…`), a Scala test, an ADR.
- **Wire** (`<PREFIX>-W<n>`): identity with the Scala service on the wire — JSON field
  names and order, headers, the event envelope and keys, rows, dead letters, metric, log
  and trace names. Source: a capture (`contracts/full-stack/20261119`, or the service's
  own). Each refines a functional row, or stands alone (`—`: observability). An exercise
  after the functional layer.

Every row says what **reaches** it: the route or topic, the input that drives it, and
the evidence (a feature step, a capture event). A row nothing drives yet is
`none yet — <the later item that makes it reachable>`: it can't be in a plan item or a
done criterion, and no check may cite it. Rows are cut by layer, then by route or topic,
never by mechanism (RPN-11 problem 3): a mechanism that spans topics (the audited send,
recipient resolution) is a row under each topic it occurs on.

A check cites the rows it judges: `@pytest.mark.behaviour("NOTIF-F6", "NOTIF-W15")`. An
acceptance scenario (gluon `tests/acceptance/features`) cites the functional rows it
exercises with a tag on the scenario or its feature: `@NOTIF-F16`; never a wire row, as
a scenario sees what a user sees, not bytes. A row is **met** when a check or scenario
cites it and every citing check and scenario passed. Scenarios count only given the
Playwright JSON report of a run against the port (`bin/verify-port … --acceptance
<report>`): a run against Scala never meets a Rust port's rows. "Met by" names what
else meets it (the port's own tests); the checks and scenarios are found from their
citations. gluon `bin/verify-port` prints, beside the check counts:
`functional 15/34, wire 14/23 (not this session's bar), not reachable yet 0` (notification-service, 2026-11-19).
CI holds this file and the citations (the acceptance suite's tags too, when it sits
beside this repo) to the rules (`gluon_contract.behaviours`,
`tests/unit/test_behaviours.py`; `uv run python -m gluon_contract.behaviours check`).

A section starts `## <service> (<PREFIX>)`; its tables sit under `### Functional` and
`### Wire`, a `####` heading per route or topic. A service without a section (or with an
empty one) is not catalogued: its checks need not cite, and `verify-port` prints no
tally for it.

## notification-service (NOTIF)

Seeded from RPN-11's nine audited-send behaviours (split by layer and topic: "no
recipient → unresolved" is NOTIF-F21, F28 and F34, on the topics that can produce it,
not on user-events), the us-27 feature, gluon's notification plan (RPN-12–20), the
capture `contracts/notification-service/20261111` (event numbers are CAPTURE.sh's `ev n`,
`gluon_contract.notification_scenarios`) and implicit behaviours N3–N10.

### Functional

#### `/emails` and health

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| NOTIF-F1 | `GET /emails` lists every email sent, newest first, with its subject, recipient and status | us-27 "it lists the emails …" (@US-27.4) | `GET /emails`; us-27 step "the operator opens my customer record" | us-27 scenarios 1–5; notification-service-rs `emails.rs` |
| NOTIF-F2 | `customerId` and `orderId` filter the list (each, both, neither) | us-27 (a customer's record); ADM-10 | `GET /emails?customerId=…&orderId=…`; us-27 step "the operator opens my customer record" | us-27; `emails.rs` |
| NOTIF-F3 | A failed send shows when (`failedAt`) and why (`error`) | ADR 0025; capture `db/sent-email.jsonl` (ev 50) | `GET /emails` over a `failed` row; capture ev 50 | `emails.rs` |
| NOTIF-F4 | gshop's origin may call `/emails` from the browser: a preflight is answered and a response carries `Access-Control-Allow-Origin` | us-27 (the admin page calls it); gluon TD-52.3 | `OPTIONS /emails`, `GET /emails` with `Origin`; capture `http/cors-*.txt` | us-27; `routes.rs` |
| NOTIF-F5 | `/health` is 200 while up; `/health/ready` is 503 while Postgres is down and 200 once it is back | ADM-6; gluon RPN-2 | `GET /health`, `GET /health/ready`; capture `http/health*.txt` | `health.rs`, `readiness.rs` |

#### user-events

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| NOTIF-F6 | A `UserRegistered` sends "Welcome to gshop" to the address it carries, and the row is marked `sent` with `sent_at` (RPN-11: mark sent) | us-27 @US-16.4 "A registered customer's record shows their welcome email"; Scala `EmailClientSuite` | user-events `UserRegistered`; capture ev 1; us-27 step "I am a registered customer" | us-27 scenario 5; `user_events.rs`, `audited_send.rs` |
| NOTIF-F7 | The carried address is used: nothing is looked up (RPN-11: carried address) | Scala `UserEventsConsumer`; ADR 0025 | user-events `UserRegistered`; capture ev 1 (no stub request) | `audited_send.rs` |
| NOTIF-F8 | The recipient is recorded with the row: by `email`, its key and address (RPN-11: resolved recipient recorded) | Scala `SentEmailStorePostgresSuite` | user-events `UserRegistered`; capture ev 1 | `audited_send.rs` |
| NOTIF-F9 | A redelivered event already `sent` is not sent again (RPN-11: duplicate of sent) | Scala `EmailClientSuite`; ADR 0010 | user-events, ev 1 redelivered (capture "duplicate eventId") | `audited_send.rs` |
| NOTIF-F10 | A redelivered event whose row is `pending` (a send interrupted after its claim) or `failed` is sent (RPN-11: pending/failed retried; N10) | Scala `SentEmailStorePostgresSuite` "claim reuses a pending row" | user-events redelivery over a `pending` or `failed` row (the check seeds it) | `audited_send.rs` |
| NOTIF-F11 | A redelivered `UserRegistered` whose row is `unresolved` is not sent again (RPN-11: duplicate of unresolved). user-events never makes such a row; order-events does (NOTIF-F22) | Scala `EmailClientSuite` | user-events redelivery over a seeded `unresolved` row | `audited_send.rs` |
| NOTIF-F12 | A send that fails transiently marks the row `failed`; the record is retried, then dead-lettered (RPN-11: transient failure) | Scala `EmailClientSuite`; gluon system-design "Consume-time lookups" | user-events `UserRegistered` with the mail sink failing | `audited_failures.rs` |
| NOTIF-F13 | An unrelated event type (`UserDeleted`) is skipped: no email, no dead letter | Scala `UserEventsConsumer` | user-events `UserDeleted`; capture ev 2 | `user_events.rs` |
| NOTIF-F14 | An undecodable envelope or payload is dead-lettered on `user-events-dlq` | ADR 0010 | user-events `{not json`, ev 3; capture `kafka/user-events-dlq.txt` | `user_events.rs` |
| NOTIF-F15 | A null value (a tombstone) is skipped: no email, no dead letter | Scala `UserEventsConsumer`; capture `null.marker` | user-events null value; capture | `user_events.rs` |

#### order-events

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| NOTIF-F16 | `OrderConfirmed` sends "Your order is confirmed" to the order's customer | us-27 @US-7.1 scenario 1 | order-events `OrderConfirmed`; capture ev 10; us-27 step "my order history eventually shows status \"Confirmed\"" | us-27 scenario 1 |
| NOTIF-F17 | `OrderPaymentFailed` sends "We couldn't process your payment" | us-27 @US-19.4 scenario 2 | order-events `OrderPaymentFailed`; capture ev 11 | us-27 scenario 2 |
| NOTIF-F18 | `OrderCancelled` sends "Your order was cancelled", saying why: customer, auth_expired, stale, operator, none, unknown | us-27 @US-9.9 @US-20.5 outline | order-events `OrderCancelled`; capture ev 12–17; us-27 step "my order is cancelled by …" | us-27 outline (3 rows) |
| NOTIF-F19 | A customer user-service no longer knows falls back to the order's guest email | ADR 0025; ADM-10 | order-events, capture ev 18 (user-service 404, order-service stub) | — (RPN-12) |
| NOTIF-F20 | A customer id user-service rejects (400) falls back to the guest email | ADR 0025 | order-events, capture ev 20 | — (RPN-12) |
| NOTIF-F21 | No recipient at all: the row is `unresolved` with its reason, nothing sent (RPN-11: mark unresolved) | Scala `EmailClientSuite`; ADR 0025 | order-events, capture ev 19 (`unknown_customer:…`) | — (RPN-12) |
| NOTIF-F22 | A redelivered event whose row is `unresolved` is not sent again | Scala `EmailClientSuite` | order-events, capture ev 19 redelivered | — (RPN-12) |
| NOTIF-F23 | An unrelated type (`OrderCreated`) is skipped | Scala `OrderEventsConsumer` | order-events, capture ev 21 | — (RPN-14) |
| NOTIF-F24 | An undecodable payload is dead-lettered on `order-events-dlq` | ADR 0010 | order-events, capture ev 22; `kafka/order-events-dlq.txt` | — (RPN-14) |
| NOTIF-F25 | A lookup failing transiently is retried inside the processing retry; user-client's breaker opens; the row is `failed` (`Circuit breaker is open`) and the record dead-lettered | gluon system-design "Consume-time lookups"; implicit behaviours 24, 25 | order-events, capture ev 50 (the flaky user stub) | — (RPN-13) |

#### payment-events

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| NOTIF-F26 | `PaymentCaptured` sends "Your payment was received" to the order's customer | us-27 @US-17.5 scenario 1 | payment-events `PaymentCaptured`; capture ev 30; us-27 step "the operator picks, packs and dispatches my order" | us-27 scenario 1 |
| NOTIF-F27 | `PaymentFailed` sends "We couldn't take your payment" | us-27 @US-19.4 scenario 2 | payment-events `PaymentFailed`; capture ev 31 | us-27 scenario 2 |
| NOTIF-F28 | An order order-service doesn't know: the row is `unresolved` (`unknown_order:…`), nothing sent | ADR 0025 | payment-events, capture ev 32 | — (RPN-12) |
| NOTIF-F29 | A guest's order is emailed to the guest address, found through the order | ADR 0025 | payment-events, capture ev 33 | — (RPN-15) |
| NOTIF-F30 | An unrelated type (`PaymentAuthorized`) is skipped | Scala `PaymentEventsConsumer` | payment-events, capture ev 34 | — (RPN-15) |

#### fulfilment-events

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| NOTIF-F31 | `DispatchConfirmed` sends "Your order has shipped", listing its items | us-27 @US-27.4 scenario 1 | fulfilment-events `DispatchConfirmed`; capture ev 40; us-27 step "the operator picks, packs and dispatches my order" | us-27 scenario 1 |
| NOTIF-F32 | `DispatchFailed` sends "We couldn't ship your order" | us-27 @US-18.4 scenario 3 | fulfilment-events `DispatchFailed`; capture ev 41; us-27 step "the operator reports a problem" | us-27 scenario 3 |
| NOTIF-F33 | A dispatch without items is dead-lettered on `fulfilment-events-dlq` | ADR 0010 | fulfilment-events, capture ev 42 | — (RPN-15) |
| NOTIF-F34 | A customer nobody knows: the row is `unresolved` (`unknown_customer:…`), nothing sent | ADR 0025 | fulfilment-events, capture ev 43 | — (RPN-15) |

### Wire

#### `/emails` and health

| Id | Behaviour | Refines | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| NOTIF-W1 | `/emails` answers byte for byte as captured: fields, their order, headers | NOTIF-F1 | capture `http/emails*.txt` | `GET /emails`; capture | `capture.rs` |
| NOTIF-W2 | An empty filter (`customerId=`) matches nothing (N3) | NOTIF-F2 | capture `http/emails-empty-param.txt` | `GET /emails?customerId=` | — |
| NOTIF-W3 | Filters compare text, not UUIDs: `not-a-uuid` is 200 (N4) | NOTIF-F2 | capture `http/emails-not-uuid.txt` | `GET /emails?customerId=not-a-uuid` | — |
| NOTIF-W4 | A repeated filter is a plain-text 400 (N5) | NOTIF-F2 | capture `http/emails-repeated-param.txt` | `GET /emails?customerId=a&customerId=b` | — |
| NOTIF-W5 | `/emails/` answers as `/emails` (N6) | NOTIF-F1 | capture `http/emails-trailing-slash.txt` | `GET /emails/` | — |
| NOTIF-W6 | Unknown query parameters are ignored (N7) | NOTIF-F2 | capture `http/emails-unknown-param.txt` | `GET /emails?foo=bar` | — |
| NOTIF-W7 | A `traceparent` doesn't change the answer | NOTIF-F1 | capture `http/emails-traceparent.txt` | `GET /emails` with `traceparent` | — |
| NOTIF-W8 | Another method on `/emails` is 405 as captured | — | capture `http/emails-post.txt`, `emails-delete.txt`, `emails-head.txt` | `POST`/`DELETE`/`HEAD /emails` | — |
| NOTIF-W9 | A preflight is answered as captured; one asking for a disallowed header is 200 with only `Vary` (N8) | NOTIF-F4 | capture `http/cors-*.txt` | `OPTIONS /emails` | `routes.rs` |
| NOTIF-W10 | An unknown path is a plain-text 404 | — | capture `http/unknown-path.txt` | `GET /nope` | `health.rs` |
| NOTIF-W11 | `/health` and `/health/ready` answer as captured; HEAD on them is a plain-text 405 without `Allow` | NOTIF-F5 | capture `http/health*.txt` | `GET`/`HEAD /health…` | `capture.rs` |

#### user-events

| Id | Behaviour | Refines | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| NOTIF-W12 | The event is claimed before it is sent: a `pending` row first, marked `sent` by a later write, `created_at` before `sent_at` (RPN-11: claim; N9) | NOTIF-F6 | Scala `EmailClientSuite`; capture `db/sent-email.jsonl` | user-events `UserRegistered` | `audited_send.rs` |
| NOTIF-W13 | The welcome row equals the capture's (ids and times aside) | NOTIF-F6 | capture `db/sent-email.jsonl` row 1 | user-events, capture ev 1 | — |
| NOTIF-W14 | A dead letter is the record unchanged: key, headers and value | NOTIF-F14 | capture `kafka/user-events-dlq.txt` | user-events `{not json`, ev 3 | — |

#### Later topics and observability

| Id | Behaviour | Refines | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| NOTIF-W15 | order-events rows, subjects and bodies byte-equal to the capture's | NOTIF-F16 | capture `db/sent-email.jsonl` ev 10–20 | order-events, capture ev 10–20 | — (RPN-14) |
| NOTIF-W16 | payment-events rows, subjects and bodies byte-equal to the capture's | NOTIF-F26 | capture ev 30–33 | payment-events, capture ev 30–33 | — (RPN-15) |
| NOTIF-W17 | fulfilment-events rows, bodies (items, a non-ASCII product name) byte-equal to the capture's | NOTIF-F31 | capture ev 40–43 | fulfilment-events, capture ev 40–43 | — (RPN-15) |
| NOTIF-W18 | Lookup call counts match system-design's retry formula and the capture's stub log | NOTIF-F25 | capture `requests.jsonl`, `stub.py` | order-events, capture ev 50 | — (RPN-13) |
| NOTIF-W19 | Traces: the consume span continues the record's `traceparent`; lookup client spans; the `/emails` server span | — | capture `otlp/` | any record or `/emails` request | — (RPN-16) |
| NOTIF-W20 | Metrics: HTTP server and client, the email journey, event age, lag, DLQ, stream restarts, breaker | — | capture `metrics*.txt` | any record or request | — (RPN-17) |
| NOTIF-W21 | Logs: field order, the message catalogue, outcome fields | — | capture `stdout.log` | any record or request | — (RPN-18) |
| NOTIF-W22 | OpenAPI: `/emails` and health in tapir's shape, Swagger UI paths | — | capture `openapi.yaml` | `GET /docs/…` | — (RPN-19) |
| NOTIF-W23 | AsyncAPI: the receive channels and payload schemas, JSON and HTML | — | capture `asyncapi.json`, `asyncapi-html/` | `GET /docs/asyncapi/…` | — (RPN-20) |

## user-service (USER)

Not catalogued yet: its 128 checks (by group) and `docs/implicit-behaviours.md` 1–25
predate this file, and its port is done. Catalogue it when it is next changed.

## cart-service (CART)

## catalog-service (CATALOG)

## inventory-service (INV)

## fulfilment-service (FUL)

## payment-service (PAY)

## order-service (ORDER)

The six services ported in the all-Rust session. Their functional tables are made there,
from the acceptance features first: every step a service serves gets a row, its source
the scenario's `@US-…` tag, reachable through the route or topic gshop or another
service drives. Their wire tables come after, from `contracts/full-stack/20261119`.

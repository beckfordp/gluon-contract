# Behaviour catalogue

What each service does, as behaviours a port must meet (gluon all-Rust prep P5; RPN-11
retro actions 1-3), of four kinds (gluon all-Rust Stage A P0.2; observability 2026-12-09).

## Kinds of behaviour

Classify a behaviour by asking these in order; the first yes is its kind.

| Order | Question | Kind | Id | Check group | In the bar | Why |
|---|---|---|---|---|---|---|
| 1 | Does a named consumer in gluon **read it directly** — a metric family a Grafana dashboard or alert rule queries, a log field the log pipeline decodes or Kibana shows? | **observability** | `<PREFIX>-O<n>` | `observability` | yes (criterion O) | A port that drops it leaves a panel blank or an alert silent, with nothing failing; the consumer is named, so the row is checkable and retires with it |
| 2 | Is it **documentation a person reads** (Swagger UI and its OpenAPI, the AsyncAPI document and page)? | **docs** | `<PREFIX>-D<n>` | `docs` | yes (criterion D) | Every service keeps its API documented; it is neither what a caller relies on nor bytes |
| 3 | Is it what a caller or consumer **observes** through the service's interface — a status and its meaning, a state change, an event and what it means, state another implementation reads (outbox, shared cache keys)? | **functional** | `<PREFIX>-F<n>` | `functional` | yes (criterion F) | What gshop, the seed scripts, the other services and the acceptance suite rely on |
| 4 | Otherwise: **sameness with the Scala service's bytes** (JSON field order, headers, plain-text errors, rows, metric/log/trace detail no consumer reads, the Scala spec documents) | **wire** | `<PREFIX>-W<n>` | `wire` | no | Byte identity is an exercise after the port: nothing gluon runs depends on it, and chasing it hid the functional gaps (sandbox turns 12–15) |

Every service has two docs rows: `<PREFIX>-D1`, Swagger UI at `/docs/` loading
`/docs/docs.yaml` (OpenAPI 3, exactly the routes served, real answers conform), and
`<PREFIX>-D2`, `/docs/asyncapi.json` (AsyncAPI 3; "publishes and consumes nothing" for a
service without events) with its page at `/docs/asyncapi/`. Behaviours every service
inherits from the template (health, readiness, logging) aren't catalogued unless
something relies on them.

Observability rows (`gluon_contract.observability`): one per log format (the fields
`filebeat.yml` decodes and `jobs/kibana-setup.yaml` shows) and one per metric family a
dashboard (`infra/k8s/observability/config/grafana/dashboards`) or alert rule
(`.../config/rules`) queries **and** the Scala service exposes (its capture's
`metrics.txt`): its type, and the queried label names the Scala service carries. Never
owed: labels the scrape adds (`service`, `pod`, `job`, `instance`), `le`, `error_type`
(only after a failure), and the JVM's and cats-effect's runtime families. The `Consumer`
cell cites each reader's gluon path, backticked. Families appear only once recorded, so
a service's observability checks scrape after its functional checks have driven it (same
session; `test_<short>_observability.py` sorts after `_functional`).

Rules CI holds (`gluon_contract.behaviours`): a check cites rows of **one kind**; a
module named for a kind (`checks/test_<short>_functional.py`, `_docs`, `_observability`,
`_wire`) holds checks of that kind only (gluon `bin/verify-port --group <kind>` runs
one); an observability row cites at least one consumer path, and every cited path exists
in gluon (a row whose consumer is gone is wire); each service's metric rows are exactly
the families its consumers read and its capture exposes (`tests/unit/test_observability_rows.py`);
a wire row refines a functional or docs row, or stands alone (`—`); an acceptance
scenario cites functional rows only.

## Rows

Every row says what **reaches** it: the route or topic, the input that drives it, and
the evidence (a feature step, a capture event). A row nothing drives yet is
`none yet — <the later item that makes it reachable>`: it can't be in a plan item or a
done criterion, and no check may cite it. Rows are cut by layer, then by route or topic,
never by mechanism (RPN-11 problem 3): a mechanism that spans topics (the audited send,
recipient resolution) is a row under each topic it occurs on.

A check cites the rows it judges: `@pytest.mark.behaviour("NOTIF-F6", "NOTIF-W15")`. An
acceptance scenario (gluon `tests/acceptance/features`) cites the functional rows it
exercises with a tag on the scenario or its feature: `@NOTIF-F16`; never a docs, observability or wire row, as
a scenario sees what a user sees, not bytes. A row is **met** when a check or scenario
cites it and every citing check and scenario passed. Scenarios count only given the
Playwright JSON report of a run against the port (`bin/verify-port … --acceptance
<report>`): a run against Scala never meets a Rust port's rows. "Met by" names what
else meets it (the port's own tests); the checks and scenarios are found from their
citations. gluon `bin/verify-port` prints, beside the check counts:
`functional 15/34, docs 0/0, observability 0/11, wire 14/23 (out of the bar), not reachable yet 0`.
CI holds this file and the citations (the acceptance suite's tags too, when it sits
beside this repo) to the rules (`gluon_contract.behaviours`,
`tests/unit/test_behaviours.py`; `uv run python -m gluon_contract.behaviours check`).

A section starts `## <service> (<PREFIX>)`; its tables sit under `### Functional`,
`### Docs`, `### Observability` and `### Wire`, a `####` heading per route or topic. A service without a section (or with an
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
| NOTIF-F31 | `DispatchConfirmed` sends "Your order has shipped", giving its tracking number (its items are decoded, not listed: Scala `shippedEmail`) | us-27 @US-27.4 scenario 1 | fulfilment-events `DispatchConfirmed`; capture ev 40; us-27 step "the operator picks, packs and dispatches my order" | us-27 scenario 1 |
| NOTIF-F32 | `DispatchFailed` sends "We couldn't ship your order" | us-27 @US-18.4 scenario 3 | fulfilment-events `DispatchFailed`; capture ev 41; us-27 step "the operator reports a problem" | us-27 scenario 3 |
| NOTIF-F33 | A dispatch without items is dead-lettered on `fulfilment-events-dlq` | ADR 0010 | fulfilment-events, capture ev 42 | — (RPN-15) |
| NOTIF-F34 | A customer nobody knows: the row is `unresolved` (`unknown_customer:…`), nothing sent | ADR 0025 | fulfilment-events, capture ev 43 | — (RPN-15) |

### Docs

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| NOTIF-D1 | Swagger UI at `/docs/` loads `/docs/docs.yaml`, OpenAPI 3 describing exactly the Scala service's operations (`/emails`, the health checks) | Stage A decisions (D1); capture `contracts/notification-service/20261111` `openapi.yaml` | `GET /docs/`, `/docs/docs.yaml` | — |
| NOTIF-D2 | `/docs/asyncapi.json` is AsyncAPI 3 receiving user-, order-, payment- and fulfilment-events, each message's required payload fields as Scala's; its page at `/docs/asyncapi/` names the channels | Stage A decisions (D2); capture `contracts/notification-service/20261111` `http/asyncapi-*.txt` | `GET /docs/asyncapi.json`, `/docs/asyncapi/` | — |

### Observability

| Id | Behaviour | Consumer | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| NOTIF-O1 | Logs as the log pipeline reads them: each JSON line starts `{"@timestamp"`, carries `level`, `message` and `logger_name`, and a traced request's lines its `trace_id` and `span_id` | `infra/k8s/observability/config/filebeat.yml`, `infra/k8s/observability/jobs/kibana-setup.yaml` | capture `contracts/notification-service/20261111` `stdout.log` | a request with `traceparent` | — |
| NOTIF-O2 | `db_client_connection_count`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| NOTIF-O3 | `db_client_connection_pending_requests`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| NOTIF-O4 | `db_client_connection_wait_time_seconds`, a histogram, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| NOTIF-O5 | `http_server_request_duration_seconds`, a histogram, labelled `http_request_method`, `http_response_status_code`, `http_route` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| NOTIF-O6 | `notifications_emails_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| NOTIF-O7 | `purekafka_circuit_breaker_state`, a gauge | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| NOTIF-O8 | `purekafka_consumer_event_age_seconds`, a histogram, labelled `messaging_consumer_group_name` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| NOTIF-O9 | `purekafka_dlq_published_total`, a counter | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| NOTIF-O10 | `purekafka_retry_attempts_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| NOTIF-O11 | `purerest_circuit_breaker_state`, a gauge | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| NOTIF-O12 | `purerest_retry_attempts_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/notification-service/20261111` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |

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

Catalogued in gluon all-Rust Stage A P0.2 from its 104 checks (by group, all predating
this file), us-16 and `docs/implicit-behaviours.md` 1–25. Wire rows are one per topic:
its checks were written for byte identity first, so each wire row holds a group of them.
Module names stay by topic (`test_user_rest`, …; `test_user_docs` became
`test_user_documentation`: a module named for a kind holds that kind only, and it holds
wire checks too): verify-port's criteria
need them by group.

### Functional

#### `/users`, `/auth`

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| USER-F1 | A signup creates the account and answers 201 with it and its first token pair | us-16 @US-16.1 "Creating an account signs me in"; capture `contracts/user-service/20261109` | `POST /users`; us-16 step "I create an account" | user-service-rs `routes.rs` |
| USER-F2 | The email is trimmed and lower-cased, at signup and at login alike | Scala `UserRoutesSuite`; capture `contracts/user-service/20261109` | `POST /users`, `POST /auth/login` | `email.rs` |
| USER-F3 | An email already registered (after normalising) is refused with 409 | us-16 @US-16.1 "An email can only be registered once" | `POST /users` twice | `routes.rs` |
| USER-F4 | An invalid email or a password under 8 characters is refused with 400 | us-16 @US-16.5; Scala `UserRoutesSuite` | `POST /users` | `routes.rs` |
| USER-F5 | Login answers the account and a fresh token pair | us-16 @US-16.2 "Signing in and out" | `POST /auth/login`; us-16 step "I sign in" | `routes.rs` |
| USER-F6 | A wrong password and an unknown email get the same 401; an empty password or an invalid email is refused | us-16 @US-16.2 "A wrong password is rejected" | `POST /auth/login` | `routes.rs` |
| USER-F7 | `GET /users/{id}` answers its id, email and creation instant; an unknown id is 404 | ADR 0025 (notification-service's recipient lookup); capture `contracts/user-service/20261109` | `GET /users/{id}`; notification-service's lookup | `routes.rs` |
| USER-F8 | gshop's origin may call it from the browser: a cross-origin answer carries the CORS headers | us-16 (gshop calls it); capture `contracts/user-service/20261109` `http/cors-*.txt` | `POST /users` with `Origin` | `routes.rs` |
| USER-F9 | `/health` is 200 while up; `/health/ready` is 503 while Postgres is down | ADM-6; capture `contracts/user-service/20261109` | `GET /health`, `GET /health/ready` | `health.rs` |

#### user-events

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| USER-F10 | A signup writes one outbox row, keyed by the user, that reaches user-events as `UserRegistered` (payload valid against the registered schema); a refused signup writes nothing | ADR 0010; notification-service's welcome email (NOTIF-F6) | `POST /users` → outbox → Debezium → `user-events` | `outbox.rs` |
| USER-F14 | The outbox envelope is the shared one (what notification-service decodes), and the stand-in routes it as Debezium does | capture `contracts/user-service/20261109` `db/outbox.jsonl`; ADR 0010; gluon `debezium-connectors-register.yaml` | `POST /users` → outbox | `outbox.rs` |

#### Stored credentials and configuration

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| USER-F11 | An access token lives one hour, a refresh token thirty days | Scala `TokenSuite`; capture `contracts/user-service/20261109` | `POST /users`, `POST /auth/login` | `tokens.rs` |
| USER-F12 | No plaintext password is stored anywhere | Scala `UserRepositorySuite` | `POST /users`; the database | `password.rs` |
| USER-F13 | An invalid setting stops startup; the PBKDF2 iteration count and the access-token lifetime are configurable | gluon `environments/local/user-service.values.yaml` | the service's environment at start | `config.rs` |

### Docs

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| USER-D1 | Swagger UI at `/docs/` loads `/docs/docs.yaml` (OpenAPI 3, the routes served; real answers conform to it) | Stage A decisions (D1); capture `contracts/user-service/20261109` `openapi.yaml` | `GET /docs`, `/docs/`, `/docs/docs.yaml` | `docs.rs` |
| USER-D2 | `/docs/asyncapi.json` documents user-events; its page is served at `/docs/asyncapi/` | Stage A decisions (D2); capture `contracts/user-service/20261109` `asyncapi.json` | `GET /docs/asyncapi`, `/docs/asyncapi/` | `docs.rs` |

### Observability

| Id | Behaviour | Consumer | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| USER-O1 | Logs as the log pipeline reads them: each JSON line starts `{"@timestamp"`, carries `level`, `message` and `logger_name`, and a traced request's lines its `trace_id` and `span_id` | `infra/k8s/observability/config/filebeat.yml`, `infra/k8s/observability/jobs/kibana-setup.yaml` | capture `contracts/user-service/20261109` `stdout.log` | a request with `traceparent` | — |
| USER-O2 | `db_client_connection_count`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/user-service/20261109` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| USER-O3 | `db_client_connection_pending_requests`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/user-service/20261109` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| USER-O4 | `db_client_connection_wait_time_seconds`, a histogram, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/user-service/20261109` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| USER-O5 | `db_client_operation_duration_seconds`, a histogram, labelled `db_operation` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-data-stores.json` | capture `contracts/user-service/20261109` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| USER-O6 | `http_server_request_duration_seconds`, a histogram, labelled `http_request_method`, `http_response_status_code`, `http_route` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/user-service/20261109` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| USER-O7 | `users_logins_total`, a counter | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/user-service/20261109` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| USER-O8 | `users_registrations_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/user-service/20261109` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |

### Wire

| Id | Behaviour | Refines | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| USER-W1 | Signup and login edges as Scala's: UTF-16 password length, ASCII-only trimming, no Content-Type check, plain-text 400 for an undecodable body, 405 for another method | USER-F1 | capture `contracts/user-service/20261109`; implicit behaviours 1–9 | `POST /users`, `POST /auth/login` | `routes.rs` |
| USER-W2 | `/users/{id}` edges as Scala's: an uppercase id answered in lower case, Java `UUID.fromString` parsing, plain-text 400, 405 | USER-F7 | capture `contracts/user-service/20261109`; implicit behaviours 10–14 | `GET /users/{id}` | `routes.rs` |
| USER-W3 | An unknown path is a plain-text 404 | — | capture `contracts/user-service/20261109` `http/unknown-path.txt` | `GET /nope` | `routes.rs` |
| USER-W4 | A CORS preflight is answered as captured | USER-F8 | capture `contracts/user-service/20261109` `http/cors-preflight.txt` | `OPTIONS /users` | `routes.rs` |
| USER-W6 | The schema is the Scala migrations'; passwords PBKDF2 and tokens SHA-256 hex as Scala stores them (a Scala hash logs in) | USER-F12 | Scala migrations; capture `contracts/user-service/20261109` `db/` | the database | `password.rs` |
| USER-W7 | Logs: logstash fields, the startup line, request lines, the message catalogue, nothing secret | — | capture `contracts/user-service/20261109` `stdout.log` | any request | `logging.rs` |
| USER-W8 | Metrics: the families, `http_route`, registrations and logins counted | — | capture `contracts/user-service/20261109` `metrics*.txt` | any request | `metrics.rs` |
| USER-W9 | Traces: the service name, `traceparent` continued, the outbox span, one trace to user-events | — | capture `contracts/user-service/20261109` `otlp/` | any request | `tracing.rs` |
| USER-W10 | The service name names the spans, logger and metrics; the event source stays `user-service` | — | gluon values file; capture `contracts/user-service/20261109` | the service's environment | `config.rs` |
| USER-W11 | The OpenAPI document is Scala's; the redirect keeps the query; HEAD is 405; an unknown file under `/docs` is an empty 404 | USER-D1 | capture `contracts/user-service/20261109` `openapi.yaml`, `http/docs-*.txt` | `GET /docs/…` | `docs.rs` |
| USER-W12 | The AsyncAPI document and its page's assets are Scala's | USER-D2 | capture `contracts/user-service/20261109` `asyncapi.json`, `asyncapi-html/` | `GET /docs/asyncapi/…` | `docs.rs` |
| USER-W13 | The events probe (`checks/test_probe.py`, RUST-6) consumes as Scala's purekafka does: a lookup per event in its trace, unknown types skipped, poison messages and persistent failures dead-lettered after both retry layers, the breaker, the metric names, a restart after a broker outage | — | gluon RUST-6; capture `contracts/user-service/20261109` | the probe's topic, its user-service stub | `events-probe` |

## cart-service (CART)

Catalogued in gluon all-Rust Stage A (cart RED) from what calls it: gshop's
`cartClient.ts` (create, get, add, remove, health), us-02 and us-14, the cluster's
readiness probe, and a Scala → Rust switch that keeps Redis (k8s-local-up resets
Postgres only). Its store is Redis alone. Wire rows (the bytes: field order, tapir's
text errors, metrics, logs) are out of the bar and not catalogued yet.

### Functional

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| CART-F1 | `POST /carts` answers 201 with a new empty cart (id, no items, createdAt = updatedAt); every call is a new cart | us-02 @US-2.1 "A new shopper's cart is empty"; capture `contracts/cart-service/20261122` `http/create-201.txt` | `POST /carts`; gshop `getOrCreateCartId` | cart-service-rs |
| CART-F2 | `GET /carts/{id}` answers the cart; an id no cart has is 404 "Cart not found"; a malformed id 400 | us-02 "I view my cart"; capture `contracts/cart-service/20261122` `http/get-*.txt` | `GET /carts/{id}` | cart-service-rs |
| CART-F3 | Adding answers the whole cart: a new sku's line, or the line incremented; updatedAt moves, createdAt stays | us-02 "Adding one more increases the quantity"; capture `contracts/cart-service/20261122` `http/add-200*.txt` | `POST /carts/{id}/items` | cart-service-rs |
| CART-F4 | A quantity outside 1..999, a line past 999, or a blank, over-long or `__` sku is 400 with its reason and changes nothing; the body is judged before the cart is looked up; a missing cart is 404 | Scala `CartRoutes` addItemEndpoint; capture `contracts/cart-service/20261122` `http/add-400-*.txt`, `add-404.txt` | `POST /carts/{id}/items` | cart-service-rs |
| CART-F5 | Removing a sku drops its line whatever its quantity; an absent sku answers the cart unchanged; a reserved sku is 400; a missing cart 404 | us-02 "Removing the product empties my cart"; us-14 "I remove it from my cart"; capture `contracts/cart-service/20261122` `http/remove-*.txt` | `DELETE /carts/{id}/items/{sku}` | cart-service-rs |
| CART-F6 | Deleting a cart is 204; after it, reading or deleting it is 404 | Scala `CartRoutes`; capture `contracts/cart-service/20261122` `http/delete-*.txt` | `DELETE /carts/{id}` | cart-service-rs |
| CART-F7 | A cart expires 24 h after its last write (every write starts the TTL again) | Scala `CartRoutes` create ("a 24h TTL (refreshed by every write)"); capture `contracts/cart-service/20261122` `redis-ttl.txt` | `POST /carts`, any write; Redis TTL | cart-service-rs |
| CART-F8 | gshop's origin may call it from the browser: any origin allowed; GET, POST and DELETE with `Content-Type` pass a preflight | gshop calls it cross-origin; Scala `Cors.scala`; capture `contracts/cart-service/20261122` `http/cors-*.txt` | `OPTIONS /carts`, `POST /carts` with `Origin` | cart-service-rs |
| CART-F9 | `/health` is 200 while up; while Redis is down `/health/ready` isn't 200 within the probe's 1 s (503 or no answer), and is 200 when it is back; a cart read while Redis is down is never answered 200 or 404 | the cluster's readiness probe; ADM-6; capture `contracts/cart-service/20261122` `http/health*.txt`, `get-500-redis-down.txt` | `GET /health`, `/health/ready`, `/carts/{id}` | cart-service-rs |
| CART-F10 | A cart the Scala service stored (hash `cart:<id>`, `__created_at`/`__updated_at`, sku → quantity) reads and updates as it was | a switch keeps Redis (gluon `bin/k8s-local-up`); capture `contracts/cart-service/20261122` `redis-hash.txt`; Scala `CartStore` | Redis, then `GET`/`POST /carts/{id}…` | cart-service-rs |

### Docs

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| CART-D1 | Swagger UI at `/docs/` loads `/docs/docs.yaml`, OpenAPI 3 describing exactly the Scala service's operations | Stage A decisions (D1); capture `contracts/cart-service/20261122` `openapi.yaml` | `GET /docs/`, `/docs/docs.yaml` | cart-service-rs |
| CART-D2 | `/docs/asyncapi.json` is an AsyncAPI 3 document with no channels; its page at `/docs/asyncapi/` says the service publishes and consumes nothing | Stage A decisions (D2); the Scala service serves none (capture `contracts/cart-service/20261122` `http/asyncapi-*.txt`: 404; all-Rust decision A6) | `GET /docs/asyncapi.json`, `/docs/asyncapi/` | cart-service-rs |

### Observability

| Id | Behaviour | Consumer | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| CART-O1 | Logs as the log pipeline reads them: each JSON line starts `{"@timestamp"`, carries `level`, `message` and `logger_name`, and a traced request's lines its `trace_id` and `span_id` | `infra/k8s/observability/config/filebeat.yml`, `infra/k8s/observability/jobs/kibana-setup.yaml` | capture `contracts/cart-service/20261122` `stdout.log` | a request with `traceparent` | — |
| CART-O2 | `cart_operations_total`, a counter, labelled `operation`, `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/cart-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| CART-O3 | `db_client_operation_duration_seconds`, a histogram, labelled `db_operation` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-data-stores.json` | capture `contracts/cart-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| CART-O4 | `http_server_request_duration_seconds`, a histogram, labelled `http_request_method`, `http_response_status_code`, `http_route` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/cart-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |

## catalog-service (CATALOG)

Catalogued in gluon all-Rust Stage A (catalog RED) from what calls it: gshop's
`catalogClient.ts` (list, get), the admin catalogue, `seed-watches.sh` (create), us-01
and us-28, and the cluster's readiness probe. Postgres is its store; Redis caches the
list pages. Brought up to ADM-12..18 (copy/media, unique SKU, retire, operator token,
search, write-invalidated cache) from the Scala tracks' `contract-deltas.md`. Wire rows
are out of the bar and not catalogued yet.

### Functional

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| CATALOG-F1 | `POST /catalogs` answers 201 with the entry (id, name, description, priceCents, sku, longDescription, imageUrl, imageAlt, status `active`, createdAt = updatedAt); a sku already used is 409 "sku already exists: <sku>" and nothing is stored | seed-watches.sh; us-28; capture `contracts/catalog-service/20261209` `http/create-201*.txt`, `create-409-duplicate-sku.txt`; ADM-12/14 | `POST /catalogs` | catalog-service-rs |
| CATALOG-F2 | A blank name, a negative price or a blank sku is 400 with its JSON reason; an undecodable body is 400 | capture `contracts/catalog-service/20261209` `http/create-400-*.txt`; Scala `CatalogRules` | `POST /catalogs` | catalog-service-rs |
| CATALOG-F3 | `GET /catalogs/{id}` answers the entry, retired ones too; an id no entry has is 404 "Catalog not found"; a malformed id 400 | us-01 product page; gshop `catalogClient.ts`; capture `contracts/catalog-service/20261209` `http/get-*.txt` | `GET /catalogs/{id}` | catalog-service-rs |
| CATALOG-F4 | `PATCH` and `PUT /catalogs/{id}` replace name, description, priceCents, longDescription, imageUrl and imageAlt (omitted optional fields cleared; sku kept, updatedAt moves); the body is judged before the lookup; a missing entry 404 | admin catalogue; capture `contracts/catalog-service/20261209` `http/patch-*.txt`, `put-*.txt`; ADM-12 | `PATCH`/`PUT /catalogs/{id}` | catalog-service-rs |
| CATALOG-F5 | `DELETE /catalogs/{id}` is 204, then the entry is gone (404 on read and on a second delete) | capture `contracts/catalog-service/20261209` `http/delete-*.txt` | `DELETE /catalogs/{id}` | catalog-service-rs |
| CATALOG-F6 | `GET /catalogs` pages newest first (ties by id) with `X-Total-Count` the true total; limit 20 and offset 0 by default; past the end `[]` with the total; items are summaries (no `longDescription` key) | us-01 @US-1.1 browse; gshop `catalogClient.ts`; capture `contracts/catalog-service/20261209` `http/list-200*.txt`; ADM-14 | `GET /catalogs` | catalog-service-rs |
| CATALOG-F7 | A limit outside 1–100 or a negative offset is 400 "Invalid pagination parameters"; a non-numeric one 400 | capture `contracts/catalog-service/20261209` `http/list-400-*.txt` | `GET /catalogs?limit&offset` | catalog-service-rs |
| CATALOG-F8 | Each unsearched page is cached in Redis at `catalog-list:g<gen>:<status>:<limit>:<offset>` as `{"catalogs","total"}` for 60 s, `<gen>` the integer at `catalog-list:gen` (missing = 0); every successful write increments it, so the next list sees the write; a page cached in that format is served as it is | US-1.2; capture `contracts/catalog-service/20261209` `redis-*.txt`, `http/list-200-after-write.txt`; ADM-12 cache invalidation, ADM-15 key | Redis, then `GET /catalogs` | catalog-service-rs |
| CATALOG-F9 | Readiness follows Postgres only: Redis down, still ready and the list answered from Postgres; Postgres down, not ready within the probe and reads 500 | the cluster's readiness probe; Scala `HealthRoutes`, `CatalogRoutes` ("falls back to Postgres if Redis fails"; its client hangs instead: capture `contracts/catalog-service/20261209` `http/list-200-redis-down.txt`, all-Rust decision A10) | `/health/ready`, `GET /catalogs` | catalog-service-rs |
| CATALOG-F10 | gshop's origin may call it from the browser: the preflight allows PATCH with Content-Type and Authorization; `X-Total-Count` is exposed | gshop (another origin; admin writes send the token, ADM-17/19); capture `contracts/catalog-service/20261209` `http/cors-*.txt` | `OPTIONS`, any route with `Origin` | catalog-service-rs |
| CATALOG-F11 | Writes (`POST`, `PATCH`, `PUT`, `DELETE`) need `Authorization: Bearer <operator token>` (scheme any case; `OPERATOR_TOKEN`, default `dev-operator-token`): missing, another scheme or wrong is 401 "Invalid operator token" and changes nothing, judged before body rules, lookup and conflict (401, then 400/404/409); an undecodable body is still 400; reads stay open | ADM-16; gshop admin, seed-watches.sh; capture `contracts/catalog-service/20261209` `http/*-401-*.txt`, `create-201-scheme-lowercase.txt`, `create-400-malformed-before-401.txt` | every write route | catalog-service-rs |
| CATALOG-F12 | imageUrl and imageAlt come as a pair: alt without url, a url over 2048 characters, a url not absolute https, url without (or with blank) alt, alt over 300 characters are each 400 with its reason, in that order; longDescription is free text | ADM-12/14; capture `contracts/catalog-service/20261209` `http/create-400-alt-*.txt`, `create-400-url-*.txt`, `patch-400-url-without-alt.txt` | `POST`, `PATCH`/`PUT /catalogs/{id}` | catalog-service-rs |
| CATALOG-F13 | Retire: `PATCH`/`PUT` take an optional `status` (`active`/`retired`; omitted keeps it; another value 400 "status must be one of active, retired", after the field rules); `GET /catalogs?status=` filters page and total by `active` (default), `retired` or `all`; another value 400 "status must be one of active, retired, all", after the pagination rules | ADM-15; admin catalogue, seed-watches.sh (`status=all`); capture `contracts/catalog-service/20261209` `http/patch-200-retire.txt`, `patch-200-status-omitted.txt`, `patch-400-*status*.txt`, `list-200-status-*.txt`, `list-400-*status*.txt` | `PATCH`/`PUT /catalogs/{id}`, `GET /catalogs?status` | catalog-service-rs |
| CATALOG-F14 | Search: `GET /catalogs?q=` keeps entries whose name or sku contains the trimmed term, any case, `%`/`_`/`\` literal, ANDed with `status`; blank is no search; over 100 characters 400 "q must be at most 100 characters", after pagination and status; `X-Total-Count` counts matches; searches aren't cached | ADM-18 admin search; capture `contracts/catalog-service/20261209` `http/list-200-q*.txt`, `list-400-q-too-long.txt`, `list-400-status-before-q.txt` | `GET /catalogs?q` | catalog-service-rs |

### Docs

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| CATALOG-D1 | Swagger UI at `/docs/` loads `/docs/docs.yaml`, OpenAPI 3 describing exactly the Scala service's operations, with the `status` and `q` list parameters and the writes' 401 | Stage A decisions (D1); capture `contracts/catalog-service/20261209` `openapi.yaml` | `GET /docs/`, `/docs/docs.yaml` | catalog-service-rs |
| CATALOG-D2 | `/docs/asyncapi.json` is an AsyncAPI 3 document with no channels; its page at `/docs/asyncapi/` says the service publishes and consumes nothing | Stage A decisions (D2); the Scala service serves none (capture `contracts/catalog-service/20261209` `http/asyncapi-*.txt`: 404; all-Rust decision A6) | `GET /docs/asyncapi.json`, `/docs/asyncapi/` | catalog-service-rs |

### Observability

| Id | Behaviour | Consumer | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| CATALOG-O1 | Logs as the log pipeline reads them: each JSON line starts `{"@timestamp"`, carries `level`, `message` and `logger_name`, and a traced request's lines its `trace_id` and `span_id` | `infra/k8s/observability/config/filebeat.yml`, `infra/k8s/observability/jobs/kibana-setup.yaml` | capture `contracts/catalog-service/20261209` `stdout.log` | a request with `traceparent` | — |
| CATALOG-O2 | `catalog_cache_requests_total`, a counter, labelled `result` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/catalog-service/20261209` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| CATALOG-O3 | `db_client_connection_count`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/catalog-service/20261209` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| CATALOG-O4 | `db_client_connection_pending_requests`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/catalog-service/20261209` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| CATALOG-O5 | `db_client_connection_wait_time_seconds`, a histogram, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/catalog-service/20261209` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| CATALOG-O6 | `db_client_operation_duration_seconds`, a histogram, labelled `db_operation` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-data-stores.json` | capture `contracts/catalog-service/20261209` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| CATALOG-O7 | `http_server_request_duration_seconds`, a histogram, labelled `http_request_method`, `http_response_status_code`, `http_route` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/catalog-service/20261209` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |

## inventory-service (INV)

Catalogued in gluon all-Rust Stage A (inventory RED) from what calls it: order-service's
`InventoryClient` (reserve, release), the admin screens (`adminClient.ts`: stock, ledger,
reconciliations), gshop's `inventoryClient.ts`, `seed-demo-data` (create), and the
cluster's readiness probe; and what it consumes: `order-events` and `fulfilment-events`.
Postgres is its store. Wire rows are out of the bar and not catalogued yet.

### Functional

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| INV-F1 | `POST /inventorys` answers 201 with the record (id, sku, quantityAvailable, quantityReserved 0, createdAt = updatedAt); a sku already stocked is 409 "Inventory already exists for this sku" | seed-demo-data; capture `contracts/inventory-service/20261122` `http/create-201*.txt`, `create-409-duplicate-sku.txt` | `POST /inventorys` | inventory-service-rs |
| INV-F2 | A blank sku or a negative quantity is 400 with its JSON reason; an undecodable body is 400 | capture `contracts/inventory-service/20261122` `http/create-400-*.txt`; Scala `StockLevels` | `POST /inventorys` | inventory-service-rs |
| INV-F3 | `GET /inventorys/{id}` answers the record; an id nothing has is 404 "Inventory not found"; a malformed id 400 | admin stock; capture `contracts/inventory-service/20261122` `http/get-*.txt` | `GET /inventorys/{id}` | inventory-service-rs |
| INV-F4 | `PATCH` and `PUT /inventorys/{id}` set quantityAvailable (sku, quantityReserved kept; updatedAt moves); negative 400; missing 404 | admin stock; capture `contracts/inventory-service/20261122` `http/patch-*.txt`, `put-200.txt` | `PATCH`/`PUT /inventorys/{id}` | inventory-service-rs |
| INV-F5 | `DELETE /inventorys/{id}` is 204, then the record is gone (404 on read and on a second delete) | capture `contracts/inventory-service/20261122` `http/delete-*.txt` | `DELETE /inventorys/{id}` | inventory-service-rs |
| INV-F6 | `GET /inventorys` lists every record in sku order; `?sku=` the one with that sku exactly, an unknown one `[]` | gshop `inventoryClient.ts` (stock badges); capture `contracts/inventory-service/20261122` `http/list-200*.txt` | `GET /inventorys` | inventory-service-rs |
| INV-F7 | `POST /inventorys/order-reservations` is all-or-nothing: 201 with the order's lines, each sku's quantity moved from available to reserved and the ledger lines active from line 0; or 409 "Insufficient stock" listing every failed line in request order (`insufficient_stock` for demand summed per sku over what's available, `unknown_sku`), nothing reserved | order-service `InventoryClient`; us-11-14 checkout; capture `contracts/inventory-service/20261122` `http/reserve-201.txt`, `reserve-409-*.txt`, `stock-after-*.txt` | `POST /inventorys/order-reservations` | inventory-service-rs |
| INV-F8 | A reservation is idempotent per orderId: while the order holds active lines, a repeat (any lines) is 201 with the lines it holds and reserves nothing more; once released or shipped, 409 "Order reservation already released or shipped" | order-service retries; capture `contracts/inventory-service/20261122` `http/reserve-201-repeat-other-lines.txt`, `reserve-409-released.txt` | `POST /inventorys/order-reservations` | inventory-service-rs |
| INV-F9 | A reservation body that isn't valid is 400 with its reason (orderId or orderItemId not a UUID, items empty, quantity not positive, an orderItemId repeated); an undecodable body 400 | capture `contracts/inventory-service/20261122` `http/reserve-400-*.txt`; Scala `ReserveOrder.validate` | `POST /inventorys/order-reservations` | inventory-service-rs |
| INV-F10 | `POST /inventorys/order-reservations/{orderId}/release` is always 204: active lines go back to available and are released with releasedAt; again, an unknown order or a non-UUID changes nothing | order-service compensation; capture `contracts/inventory-service/20261122` `http/release-204*.txt`, `stock-after-release.txt` | `POST …/{orderId}/release` | inventory-service-rs |
| INV-F11 | `GET /inventorys/order-reservations` lists the ledger by order then line, filtered by `?orderId` and `?status` (active, released, shipped); another status or a non-UUID orderId is 400 with its reason | admin ledger (`adminClient.ts`); capture `contracts/inventory-service/20261122` `http/ledger-*.txt` | `GET /inventorys/order-reservations` | inventory-service-rs |
| INV-F12 | OrderCancelled on `order-events` releases the order's active lines; if they were already shipped, nothing moves and the order is flagged `cancel_after_dispatch` | us-09-21 cancellation; Scala `OrderCancelledConsumer`; capture `contracts/inventory-service/20261122` `db/ledger.txt`, `db/reconciliation.txt` | `order-events` | inventory-service-rs |
| INV-F13 | DispatchConfirmed on `fulfilment-events` ships the order's active lines (reserved down, available unchanged), a duplicate changes nothing; if they were released, the order is flagged `dispatch_after_release`; an order never reserved is skipped | us-17-19 fulfilment; Scala `FulfilmentEventConsumer`; capture `contracts/inventory-service/20261122` `db/*.txt` | `fulfilment-events` | inventory-service-rs |
| INV-F14 | A record it can't handle (undecodable, a payload without orderId, a non-UUID orderId) goes to `<topic>-dlq` once with its key and value; an unrelated eventType is skipped; the consumer moves on | docs/system-design.md "Envelope"; capture `contracts/inventory-service/20261122` `kafka/*-dlq.txt`, `kafka/consumer-groups.txt` | `order-events`, `fulfilment-events` | inventory-service-rs |
| INV-F15 | `GET /reconciliations` lists flags (orderId, reason, status, createdAt, operatorId, note, resolvedAt) newest first, filtered by `?status` (open, resolved; another is 400) and `?orderId` (a non-UUID `[]`) | admin reconciliations (ADM-4); capture `contracts/inventory-service/20261122` `http/recon-*.txt` | `GET /reconciliations` | inventory-service-rs |
| INV-F16 | `PATCH /reconciliations/{orderId}` resolves a flag for a `Bearer` operator token (scheme any case, token trimmed; else 401 "Invalid operator token"), recording the operator, the note and resolvedAt; a status other than `resolved` 400; no flag 404; the first resolver wins, a repeat 200 unchanged | admin reconciliations (ADM-4, ADR 0024/0026); capture `contracts/inventory-service/20261122` `http/resolve-*.txt`; Scala `OperatorAuth` | `PATCH /reconciliations/{orderId}` | inventory-service-rs |
| INV-F17 | Readiness follows Postgres: down, not ready within the probe and reads 500; liveness stays | the cluster's readiness probe; capture `contracts/inventory-service/20261122` `http/health-*.txt`, `get-500-postgres-down.txt` | `/health/ready` | inventory-service-rs |
| INV-F18 | gshop's origin may call it from the browser: the preflight allows PATCH with Content-Type and Authorization for any origin | gshop admin (another origin); capture `contracts/inventory-service/20261122` `http/cors-*.txt` | `OPTIONS`, any route with `Origin` | inventory-service-rs |

### Docs

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| INV-D1 | Swagger UI at `/docs/` loads `/docs/docs.yaml`, OpenAPI 3 describing exactly the Scala service's operations | Stage A decisions (D1); capture `contracts/inventory-service/20261122` `openapi.yaml` | `GET /docs/`, `/docs/docs.yaml` | inventory-service-rs |
| INV-D2 | `/docs/asyncapi.json` is AsyncAPI 3 receiving OrderCancelled on `order-events` and DispatchConfirmed on `fulfilment-events`, payloads' required fields as Scala's; its page at `/docs/asyncapi/` names both | Stage A decisions (D2); capture `contracts/inventory-service/20261122` `http/asyncapi-*.txt` | `GET /docs/asyncapi.json`, `/docs/asyncapi/` | inventory-service-rs |

### Observability

| Id | Behaviour | Consumer | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| INV-O1 | Logs as the log pipeline reads them: each JSON line starts `{"@timestamp"`, carries `level`, `message` and `logger_name`, and a traced request's lines its `trace_id` and `span_id` | `infra/k8s/observability/config/filebeat.yml`, `infra/k8s/observability/jobs/kibana-setup.yaml` | capture `contracts/inventory-service/20261122` `stdout.log` | a request with `traceparent` | — |
| INV-O2 | `db_client_connection_count`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| INV-O3 | `db_client_connection_pending_requests`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| INV-O4 | `db_client_connection_wait_time_seconds`, a histogram, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| INV-O5 | `db_client_operation_duration_seconds`, a histogram, labelled `db_operation` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-data-stores.json` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| INV-O6 | `http_server_request_duration_seconds`, a histogram, labelled `http_request_method`, `http_response_status_code`, `http_route` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| INV-O7 | `inventory_reservation_outcome_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| INV-O8 | `purekafka_circuit_breaker_state`, a gauge | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| INV-O9 | `purekafka_consumer_event_age_seconds`, a histogram, labelled `messaging_consumer_group_name` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| INV-O10 | `purekafka_dlq_published_total`, a counter | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| INV-O11 | `purekafka_retry_attempts_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| INV-O12 | `reconciliation_flags_recorded_total`, a counter, labelled `reason` | `infra/k8s/observability/config/rules/reconciliation.yml` | capture `contracts/inventory-service/20261122` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |

## fulfilment-service (FUL)

Catalogued in gluon all-Rust Stage A (fulfilment RED) from what calls it: the gshop admin
fulfilment screen (list, steps), the demo's simulate-next, the admin screens
(reconciliations), and the cluster's readiness probe; what it calls: order-service
(`GET /orders/{id}`, the harness's stub here); what it consumes: `payment-events` and
`order-events`; and what it writes to its outbox for `fulfilment-events`. Postgres is its
store. Wire rows (Debezium routing, trace headers, metrics) are out of the bar and not
catalogued yet.

### Functional

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| FUL-F1 | PaymentAuthorized on `payment-events` asks order-service for `GET /orders/{orderId}` and creates a PENDING task with its lines {sku, productName, quantity, unitPriceCents} and shipping address (createdAt = updatedAt; no tracking, carrier or failure; nothing in the outbox); a second for the order changes nothing | us-17-19 fulfilment; capture `contracts/fulfilment-service/20261123` `db/tasks-after-authorized.txt`, `stubs/order-service.txt`; Scala `PaymentAuthorizedConsumer`, `OrderClient` | `payment-events` | fulfilment-service-rs |
| FUL-F2 | An order order-service doesn't know (404), or one without a shipping address, is skipped: no task, nothing dead-lettered | capture `contracts/fulfilment-service/20261123` `db/tasks-after-authorized.txt`; Scala `OrderLookup` | `payment-events` | fulfilment-service-rs |
| FUL-F3 | order-service failing (503) is retried, then the record goes to `payment-events-dlq` once with its key and value; no task | capture `contracts/fulfilment-service/20261123` `kafka/payment-events-dlq.txt`, `db/task-after-order-unavailable.txt`; `application.conf` order-client resilience | `payment-events` | fulfilment-service-rs |
| FUL-F4 | A `payment-events` record it can't act on (not JSON, a payload missing a field, an orderId not a UUID, another eventType) is skipped without a lookup, not dead-lettered; the consumer moves on | capture `contracts/fulfilment-service/20261123` `kafka/payment-events-dlq.txt`; Scala `PaymentAuthorizedConsumer.run` | `payment-events` | fulfilment-service-rs |
| FUL-F5 | `GET /fulfilment-tasks` lists every task oldest first, {orderId, state, items, shippingAddress, trackingNo, carrier, failureReason, createdAt, updatedAt}; `?state=` filters on the exact state; another (lower case, blank) 400 "Unknown state: <s>" | gshop admin fulfilment (US-17/18); capture `contracts/fulfilment-service/20261123` `http/list-*.txt` | `GET /fulfilment-tasks` | fulfilment-service-rs |
| FUL-F6 | `start-picking` (PENDING → PICKING) and `pack` (PICKING → PACKED) answer 200 with the task, writing nothing; a step its state doesn't allow 409 "Cannot transition order <id> from <STATE>"; a task nothing has 404 "Fulfilment task not found"; a malformed id 400 | gshop admin fulfilment; capture `contracts/fulfilment-service/20261123` `http/start-picking-*.txt`, `pack-*.txt`; Scala `FulfilmentLifecycle` | `POST /fulfilment-tasks/{orderId}/start-picking`, `/pack` | fulfilment-service-rs |
| FUL-F7 | `dispatch` moves PACKED → DISPATCHED with trackingNo and carrier trimmed and writes one `DispatchConfirmed` {orderId, trackingNo, items} outbox row keyed and correlated by the order, source fulfilment-service; a blank field 400 "trackingNo and carrier are required" (before the lookup); an undecodable body 400; again 409 | gshop admin fulfilment, us-17-19; capture `contracts/fulfilment-service/20261123` `http/dispatch-*.txt`, `db/outbox.txt`; Scala `FulfilmentEvents` | `POST /fulfilment-tasks/{orderId}/dispatch` | fulfilment-service-rs |
| FUL-F8 | `fail` moves PENDING, PICKING or PACKED → DISPATCH_FAILED with the reason trimmed and writes one `DispatchFailed` {orderId, reason}; a blank reason 400 "reason is required" (even for a task nothing has); from a terminal state 409 | us-18 dispatch failure; capture `contracts/fulfilment-service/20261123` `http/fail-*.txt`, `db/outbox.txt` | `POST /fulfilment-tasks/{orderId}/fail` | fulfilment-service-rs |
| FUL-F9 | `simulate-next` (on in gluon-local) walks PENDING → PICKING → PACKED → DISPATCHED, minting `GLN-` + 8 upper-case hex and carrier DHL Express; terminal 409 "Order <id> is already <STATE>"; `forceFailure` fails it, reason "Simulated dispatch failure" or the one given; a task nothing has 404; no body 400 | the demo, us-17-19; capture `contracts/fulfilment-service/20261123` `http/simulate-*.txt`; Scala `FulfilmentRoutes.simulate` | `POST /fulfilment-tasks/{orderId}/simulate-next` | fulfilment-service-rs |
| FUL-F10 | OrderCancelled on `order-events` (reason optional) cancels a PENDING, PICKING or PACKED task, writing nothing; a DISPATCHED one stays and is flagged `cancel_after_dispatch` once; a DISPATCH_FAILED or CANCELLED task, or none, is skipped | us-09-21 cancellation; capture `contracts/fulfilment-service/20261123` `db/tasks-after-events.txt`, `db/reconciliation.txt`; Scala `OrderCancelledConsumer` | `order-events` | fulfilment-service-rs |
| FUL-F11 | An `order-events` record it can't act on (not JSON, an OrderCancelled payload missing a field, an orderId not a UUID) goes to `order-events-dlq` once with its key and value; another eventType is skipped; the consumer moves on | capture `contracts/fulfilment-service/20261123` `kafka/order-events-dlq.txt`, `kafka/consumer-groups.txt` | `order-events` | fulfilment-service-rs |
| FUL-F12 | `GET /reconciliations` lists flags (orderId, reason, status, createdAt, operatorId, note, resolvedAt) newest first, filtered by `?status` (open, resolved; another 400) and `?orderId` (one nothing has, or not a UUID, an empty list) | admin reconciliations (ADM-4); capture `contracts/fulfilment-service/20261123` `http/recon-*.txt` | `GET /reconciliations` | fulfilment-service-rs |
| FUL-F13 | `PATCH /reconciliations/{orderId}` resolves a flag for a `Bearer` operator token (scheme any case, token trimmed; else 401), recording the operator, note and resolvedAt; another status 400; no flag 404 "Reconciliation flag not found"; the first resolver wins | admin reconciliations (ADM-4, ADR 0024/0026); capture `contracts/fulfilment-service/20261123` `http/resolve-*.txt` | `PATCH /reconciliations/{orderId}` | fulfilment-service-rs |
| FUL-F14 | Readiness follows Postgres: down, not ready within the probe and the list 500; liveness stays | the cluster's readiness probe; capture `contracts/fulfilment-service/20261123` `http/health-*.txt`, `list-500-postgres-down.txt` | `/health/ready` | fulfilment-service-rs |
| FUL-F15 | gshop's origin may call it from the browser: the preflight allows POST with Content-Type and Authorization for any origin | gshop admin (another origin); capture `contracts/fulfilment-service/20261123` `http/cors-*.txt` | `OPTIONS`, any route with `Origin` | fulfilment-service-rs |

### Docs

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| FUL-D1 | Swagger UI at `/docs/` loads `/docs/docs.yaml`, OpenAPI 3 describing exactly the Scala service's operations | Stage A decisions (D1); capture `contracts/fulfilment-service/20261123` `openapi.yaml` | `GET /docs/`, `/docs/docs.yaml` | fulfilment-service-rs |
| FUL-D2 | `/docs/asyncapi.json` is AsyncAPI 3 sending DispatchConfirmed and DispatchFailed on `fulfilment-events`, receiving PaymentAuthorized on `payment-events` and OrderCancelled on `order-events`, payloads' required fields as Scala's; its page at `/docs/asyncapi/` names them | Stage A decisions (D2); capture `contracts/fulfilment-service/20261123` `http/asyncapi-*.txt` | `GET /docs/asyncapi.json`, `/docs/asyncapi/` | fulfilment-service-rs |

### Observability

| Id | Behaviour | Consumer | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| FUL-O1 | Logs as the log pipeline reads them: each JSON line starts `{"@timestamp"`, carries `level`, `message` and `logger_name`, and a traced request's lines its `trace_id` and `span_id` | `infra/k8s/observability/config/filebeat.yml`, `infra/k8s/observability/jobs/kibana-setup.yaml` | capture `contracts/fulfilment-service/20261123` `stdout.log` | a request with `traceparent` | — |
| FUL-O2 | `db_client_connection_count`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O3 | `db_client_connection_pending_requests`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O4 | `db_client_connection_wait_time_seconds`, a histogram, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O5 | `db_client_operation_duration_seconds`, a histogram, labelled `db_operation` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-data-stores.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O6 | `fulfilment_backlog_oldest_age_seconds`, a gauge, labelled `state` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O7 | `fulfilment_backlog_size`, a gauge, labelled `state` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O8 | `fulfilment_step_duration_seconds`, a histogram, labelled `from`, `to` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O9 | `fulfilment_tasks_total`, a counter | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O10 | `fulfilment_transitions_total`, a counter, labelled `to` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O11 | `http_server_request_duration_seconds`, a histogram, labelled `http_request_method`, `http_response_status_code`, `http_route` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O12 | `purekafka_circuit_breaker_state`, a gauge | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O13 | `purekafka_consumer_event_age_seconds`, a histogram, labelled `messaging_consumer_group_name` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O14 | `purekafka_dlq_published_total`, a counter | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O15 | `purekafka_retry_attempts_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O16 | `purerest_circuit_breaker_state`, a gauge | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O17 | `purerest_retry_attempts_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| FUL-O18 | `reconciliation_flags_recorded_total`, a counter, labelled `reason` | `infra/k8s/observability/config/rules/reconciliation.yml` | capture `contracts/fulfilment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |

## payment-service (PAY)

Catalogued in gluon all-Rust Stage A (payment RED) from what calls it: order-service's
`PaymentClient` (authorize), gshop (`paymentClient.ts`: methods), the admin screens
(expire, reconciliations), `seed-demo-data`, and the cluster's readiness probe; what it
consumes: `order-events` and `fulfilment-events`; and what it writes to its outbox for
`payment-events`. Postgres is its store; the gateway is simulated in-process. Wire rows
(Debezium routing, trace headers) are out of the bar and not catalogued yet.

### Functional

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| PAY-F1 | `POST /payments/methods` answers 201 {id, last4, brand, expiry}, never the number; the store keeps `tok_<brand>_<last4>` and the billing address; spaces allowed; brand visa, mastercard, amex or other by prefix | gshop checkout (`paymentClient.ts`), seed-demo-data; capture `contracts/payment-service/20261123` `http/method-201-*.txt`, `db/payment-methods.txt`; Scala `Card` | `POST /payments/methods` | payment-service-rs |
| PAY-F2 | A card failing length, digits or Luhn, an expiry not `MM/YY` or past, a blank customerId, or a billing address missing line1, city or postalCode, or a country not ISO alpha-2, is 400 with its JSON reason | us-14 checkout failures; capture `contracts/payment-service/20261123` `http/method-400-*.txt`; Scala `Card.validate`, `Address.validate` | `POST /payments/methods` | payment-service-rs |
| PAY-F3 | `POST /payments` answers 201 with the payment `pending` (createdAt = updatedAt); a second for the order 409 "Order <id> already has a payment"; a blank orderId or an amount not positive 400 with its reason; an undecodable body 400 | capture `contracts/payment-service/20261123` `http/create-*.txt`; Scala `PaymentRoutes`, `PaymentRules` | `POST /payments` | payment-service-rs |
| PAY-F4 | `GET` and `DELETE /payments/{id}`: the payment, 204 then gone; an id nothing has 404 "Payment not found"; a malformed id 400 | capture `contracts/payment-service/20261123` `http/get-*.txt`, `delete-*.txt` | `GET`/`DELETE /payments/{id}` | payment-service-rs |
| PAY-F5 | `POST /payments/authorize` approved: 200 {authId `auth_<uuid>`, expiresAt seven days on}, the payment `authorized` on the method, and one `PaymentAuthorized` {orderId, authId, expiresAt, timestamp} outbox row keyed and correlated by the order, source payment-service | order-service `PaymentClient` (us-11-14 checkout); capture `contracts/payment-service/20261123` `http/authorize-200.txt`, `db/payments-after-authorize.txt`, `db/outbox-after-authorize.txt` | `POST /payments/authorize` | payment-service-rs |
| PAY-F6 | Declined: 402 {error "Payment declined", reason}, the payment `failed` with the reason and no hold, nothing in the outbox; a retry replays the 402 | us-14 checkout failures; capture `contracts/payment-service/20261123` `http/authorize-402-*.txt` | `POST /payments/authorize` | payment-service-rs |
| PAY-F7 | An authorization replays per order (same authId, no second row); another amount or method, or a payment without one, is 409 "Order already has a payment with a different amount or payment method" | order-service retries; capture `contracts/payment-service/20261123` `http/authorize-200-replay.txt`, `authorize-409-*.txt`; Scala `AuthorizeRoutes.replay` | `POST /payments/authorize` | payment-service-rs |
| PAY-F8 | A method nothing has is 404 "Payment method not found"; an amount not positive or a blank orderId 400 with its reason; a paymentMethodId not a UUID or an undecodable body 400; an orderId needn't be a UUID | capture `contracts/payment-service/20261123` `http/authorize-404-method.txt`, `authorize-400-*.txt`, `authorize-200-text-order.txt` | `POST /payments/authorize` | payment-service-rs |
| PAY-F9 | `POST /payments/authorizations/{orderId}/expire` with the operator token voids a live hold (200 with the payment) and writes `PaymentAuthorizationExpired` {orderId, timestamp}; again 409 "Payment is voided, not authorized" (and a replayed authorize 409 "… in status voided"); a failed one 409 "Payment is failed, not authorized"; no payment 404; no or a wrong token 401 "Invalid operator token" | admin console expire (ADM-5), us-24-25 admin orders; capture `contracts/payment-service/20261123` `http/expire-*.txt`, `db/outbox-after-expire.txt`; Scala `ExpiryTriggerRoutes` | `POST /payments/authorizations/{orderId}/expire` | payment-service-rs |
| PAY-F10 | DispatchConfirmed on `fulfilment-events` captures an authorized payment and writes `PaymentCaptured` {orderId, amountCents, timestamp}; a duplicate changes nothing; a captured one can't be expired (409 "Payment is captured, not authorized") | us-17-19 fulfilment; Scala `FulfilmentEventConsumer`; capture `contracts/payment-service/20261123` `db/*-after-events.txt`, `http/expire-409-captured.txt` | `fulfilment-events` | payment-service-rs |
| PAY-F11 | A declined capture fails the payment (`capture_failed`) and writes `PaymentFailed` {orderId, paymentId, amountCents, reason, timestamp} | us-17-19 (card declined at capture); capture `contracts/payment-service/20261123` `db/*-after-events.txt` (order …11) | `fulfilment-events` | payment-service-rs |
| PAY-F12 | DispatchFailed on `fulfilment-events` and OrderCancelled on `order-events` void an authorized payment, writing nothing; a duplicate changes nothing | us-09-21 cancellation, us-18 dispatch failure; capture `contracts/payment-service/20261123` `db/payments-after-events.txt` (orders …12, …13) | `fulfilment-events`, `order-events` | payment-service-rs |
| PAY-F13 | A late event after another outcome flags the order once: voided then DispatchConfirmed `capture_after_void`; captured then OrderCancelled or DispatchFailed `void_after_capture`; declined then DispatchConfirmed `capture_after_failed`; the status stands; an order with no payment is skipped | Scala `PaymentRace`, the consumers; capture `contracts/payment-service/20261123` `db/reconciliation.txt` | `fulfilment-events`, `order-events` | payment-service-rs |
| PAY-F14 | A record it can't act on (undecodable, a payload missing a field, DispatchConfirmed without items, another eventType on `fulfilment-events`) goes to `<topic>-dlq` once with its key and value; another eventType on `order-events` is skipped; the consumers move on | docs/system-design.md "Envelope"; capture `contracts/payment-service/20261123` `kafka/*-dlq.txt`, `kafka/consumer-groups.txt` | `order-events`, `fulfilment-events` | payment-service-rs |
| PAY-F15 | `GET /reconciliations` lists flags (orderId, reason, status, createdAt, operatorId, note, resolvedAt) newest first, filtered by `?status` (open, resolved; another 400) and `?orderId` | admin reconciliations (ADM-4); capture `contracts/payment-service/20261123` `http/recon-*.txt` | `GET /reconciliations` | payment-service-rs |
| PAY-F16 | `PATCH /reconciliations/{orderId}` resolves a flag for a `Bearer` operator token (scheme any case, token trimmed; else 401), recording the operator, note and resolvedAt; another status 400; no flag 404 "Reconciliation flag not found"; the first resolver wins | admin reconciliations (ADM-4, ADR 0024/0026); capture `contracts/payment-service/20261123` `http/resolve-*.txt`; Scala `OperatorAuth` | `PATCH /reconciliations/{orderId}` | payment-service-rs |
| PAY-F17 | Readiness follows Postgres: down, not ready within the probe and reads 500; liveness stays | the cluster's readiness probe; capture `contracts/payment-service/20261123` `http/health-*.txt`, `get-500-postgres-down.txt` | `/health/ready` | payment-service-rs |
| PAY-F18 | gshop's origin may call it from the browser: the preflight allows POST with Content-Type and Authorization for any origin | gshop checkout and admin (another origin); capture `contracts/payment-service/20261123` `http/cors-*.txt` | `OPTIONS`, any route with `Origin` | payment-service-rs |

### Docs

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| PAY-D1 | Swagger UI at `/docs/` loads `/docs/docs.yaml`, OpenAPI 3 describing exactly the Scala service's operations | Stage A decisions (D1); capture `contracts/payment-service/20261123` `openapi.yaml` | `GET /docs/`, `/docs/docs.yaml` | payment-service-rs |
| PAY-D2 | `/docs/asyncapi.json` is AsyncAPI 3 sending PaymentAuthorized, PaymentCaptured, PaymentFailed and PaymentAuthorizationExpired on `payment-events`, receiving DispatchConfirmed and DispatchFailed on `fulfilment-events` and OrderCancelled on `order-events`, payloads' required fields as Scala's; its page at `/docs/asyncapi/` names them | Stage A decisions (D2); capture `contracts/payment-service/20261123` `http/asyncapi-*.txt` | `GET /docs/asyncapi.json`, `/docs/asyncapi/` | payment-service-rs |

### Observability

| Id | Behaviour | Consumer | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| PAY-O1 | Logs as the log pipeline reads them: each JSON line starts `{"@timestamp"`, carries `level`, `message` and `logger_name`, and a traced request's lines its `trace_id` and `span_id` | `infra/k8s/observability/config/filebeat.yml`, `infra/k8s/observability/jobs/kibana-setup.yaml` | capture `contracts/payment-service/20261123` `stdout.log` | a request with `traceparent` | — |
| PAY-O2 | `db_client_connection_count`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O3 | `db_client_connection_pending_requests`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O4 | `db_client_connection_wait_time_seconds`, a histogram, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O5 | `db_client_operation_duration_seconds`, a histogram, labelled `db_operation` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-data-stores.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O6 | `http_server_request_duration_seconds`, a histogram, labelled `http_request_method`, `http_response_status_code`, `http_route` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O7 | `payments_authorizations_expired_total`, a counter | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O8 | `payments_authorize_outcome_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O9 | `payments_capture_outcome_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O10 | `payments_uncaptured_count`, a gauge | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O11 | `payments_uncaptured_oldest_age_seconds`, a gauge | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O12 | `payments_voided_total`, a counter | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O13 | `purekafka_circuit_breaker_state`, a gauge | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O14 | `purekafka_consumer_event_age_seconds`, a histogram, labelled `messaging_consumer_group_name` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O15 | `purekafka_dlq_published_total`, a counter | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O16 | `purekafka_retry_attempts_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| PAY-O17 | `reconciliation_flags_recorded_total`, a counter, labelled `reason` | `infra/k8s/observability/config/rules/reconciliation.yml` | capture `contracts/payment-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |

## order-service (ORDER)

Catalogued in gluon all-Rust Stage A (order RED) from what calls it: gshop (checkout,
order page and history), the admin screens (orders, cancel, reconciliations),
notification-service's order lookup, `seed-demo-data`, and the cluster's readiness probe;
what it calls: inventory-service (reserve, release) and payment-service (authorize), the
harness's stubs here; what it consumes: `payment-events` and `fulfilment-events`; and what
it writes to its outbox for `order-events`. Postgres is its store, Redis caches each
customer's history. Wire rows (Debezium routing, trace headers, metrics) are out of the
bar and not catalogued yet.

### Functional

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| ORDER-F1 | `POST /orders` validates, reserves every line with inventory-service (`POST /inventorys/order-reservations` {orderId, items [{orderItemId, sku, quantity}]}), authorizes the total with payment-service (`POST /payments/authorize` {orderId, amountCents, paymentMethodId}), then saves the order `authorized`: 201 {id, customerId, totalCents, status, items [{id, sku, productName, unitPriceCents, quantity}], createdAt, updatedAt, shippingAddress}; a guest `email` is trimmed and lower-cased (`guestEmail`), a blank one absent | gshop checkout (us-11-14), seed-demo-data; capture `contracts/order-service/20261123` `http/checkout-201*.txt`, `stubs/*.txt`; Scala `OrderRoutes.serverEndpoint` | `POST /orders` | order-service-rs |
| ORDER-F2 | A checkout with no items, a quantity below 1, a unit price below 0, a total past the Int range, a shipping address missing line1, city or postalCode or a country not ISO alpha-2, a paymentMethodId not a UUID, or an email not an address, is 400 with its JSON reason (the first one, items before the address); an undecodable body 400; nothing is called or saved | us-14 checkout failures; capture `contracts/order-service/20261123` `http/checkout-400-*.txt`, `db/orders-after-checkout.txt`; Scala `validateCheckout`, `Pricing`, `Address`, `GuestEmail` | `POST /orders` | order-service-rs |
| ORDER-F3 | Lines inventory can't reserve: 409 {error "Insufficient stock", reservationFailures [{sku, reason}]}; nothing saved, payment not called, nothing released | us-14 out of stock; capture `contracts/order-service/20261123` `http/checkout-409-stock.txt` | `POST /orders` | order-service-rs |
| ORDER-F4 | A declined authorization is 402 {error "Payment declined", paymentFailure {reason}}, an unknown method 400 "Payment method not found", and payment-service or inventory-service unavailable 503 "Payment service unavailable" / "Inventory service unavailable"; each releases the reservation (`POST /inventorys/order-reservations/{orderId}/release`) and saves nothing | us-14 declined, retry; capture `contracts/order-service/20261123` `http/checkout-402-declined.txt`, `checkout-400-method-unknown.txt`, `checkout-503-*.txt`, `stubs/inventory-service.txt` | `POST /orders` | order-service-rs |
| ORDER-F5 | `GET /orders/{id}`: the order, its items by SKU, its shipping address and guest email; an id nothing has 404 "Order not found"; a malformed id 400 | gshop order page, notification-service's order lookup; capture `contracts/order-service/20261123` `http/get-*.txt` | `GET /orders/{id}` | order-service-rs |
| ORDER-F6 | `GET /orders?customerId=` is the customer's history newest first, cached in Redis at `order-history:v2:<customerId>` for 60 s: an order placed since isn't in the cached list until the entry goes; Redis down, it is read from Postgres; no customerId 400 | gshop order history (US-8.1); capture `contracts/order-service/20261123` `http/history-*.txt`, `redis/*.txt`; Scala `OrderHistoryCache` | `GET /orders` | order-service-rs |
| ORDER-F7 | `GET /admin/orders` lists every order newest first, filtered by `?status` and `?customerId` (blank means absent); an unknown status 400 "Invalid order status: '<s>'" | admin orders (ADM-4, us-24-25); capture `contracts/order-service/20261123` `http/admin-*.txt` | `GET /admin/orders` | order-service-rs |
| ORDER-F8 | `PATCH` (or `PUT`) `/orders/{id}` {status cancelled} cancels an `authorized` order: 200 with it, one `OrderCancelled` {orderId, customerId, timestamp, reason, actor {type, id}} outbox row keyed and correlated by the order, source order-service, and its cancellation audit; reason and actor `customer` and the customer without a token, `operator` and the operator with a `Bearer` operator token (scheme any case, token trimmed); a repeat is 200 with nothing new | us-09-21 cancellation, us-24-25 operator cancel; capture `contracts/order-service/20261123` `http/cancel-200*.txt`, `cancel-put-200-operator.txt`, `db/outbox.txt`, `db/cancellation-audit.txt`; Scala `updateLogic`, `OrderCancellation` | `PATCH`/`PUT /orders/{id}` | order-service-rs |
| ORDER-F9 | A cancel it refuses: a wrong or non-Bearer token 401 "Invalid operator token"; a status it doesn't know 400 "Invalid order status: '<s>'"; another known status, or an order past `authorized`, 409 "Illegal status transition to '<s>'"; an id nothing has 404; a malformed id or an undecodable body 400 | us-09-21 (cancel after dispatch); capture `contracts/order-service/20261123` `http/cancel-4*.txt` | `PATCH`/`PUT /orders/{id}` | order-service-rs |
| ORDER-F10 | `DELETE /orders/{id}` deletes the order and its items, 204, writing no event; again 404; a malformed id 400 | capture `contracts/order-service/20261123` `http/delete-*.txt` | `DELETE /orders/{id}` | order-service-rs |
| ORDER-F11 | On `payment-events`, PaymentCaptured confirms an `authorized` or `dispatched` order and writes `OrderConfirmed` {orderId, customerId, timestamp} | us-17-19 fulfilment; capture `contracts/order-service/20261123` `db/orders-after-events.txt`, `db/outbox.txt` (E1, E2); Scala `PaymentEventConsumer` | `payment-events` | order-service-rs |
| ORDER-F12 | PaymentFailed moves an `authorized` or `dispatched` order to `payment_failed`, writes `OrderPaymentFailed` {orderId, customerId, reason, timestamp} and flags the order for reconciliation with the reason | us-17-19 (card declined at capture); capture `contracts/order-service/20261123` `db/*.txt` (E3) | `payment-events` | order-service-rs |
| ORDER-F13 | PaymentAuthorizationExpired cancels an `authorized` order: `OrderCancelled` with reason `auth_expired` and actor system `payment-service`, and its audit | us-24-25 operator expires; capture `contracts/order-service/20261123` `db/*.txt` (E4) | `payment-events` | order-service-rs |
| ORDER-F14 | On `fulfilment-events`, DispatchConfirmed moves an `authorized` order to `dispatched` and DispatchFailed to `dispatch_failed`, writing nothing; DispatchFailed then releases its stock with inventory-service, and a failed release flags the order "inventory release failed after DispatchFailed: …" | us-17-19, us-18 dispatch failure; capture `contracts/order-service/20261123` `db/*.txt` (E2, E5, E9), `stubs/inventory-service.txt`; Scala `FulfilmentEventConsumer` | `fulfilment-events` | order-service-rs |
| ORDER-F15 | An event its order's status doesn't allow changes nothing and flags the order once "<eventType> rejected from <status>"; one that would leave the status as it is (a duplicate) flags nothing; an order nothing has is skipped | Scala `OrderLifecycle`, `logOutcome`, `reconcileIfContradiction`; capture `contracts/order-service/20261123` `db/reconciliation.txt` (E6, E7, E8, E10) | `payment-events`, `fulfilment-events` | order-service-rs |
| ORDER-F16 | A record it can't act on (undecodable, a payload missing a field, an orderId not a UUID, DispatchConfirmed without items, another eventType) is skipped, not dead-lettered; one it can't store (Postgres down) goes to `<topic>-dlq` after its retries; the consumers move on | docs/system-design.md "Envelope"; capture `contracts/order-service/20261123` `kafka/*.txt` | `payment-events`, `fulfilment-events` | order-service-rs |
| ORDER-F17 | `GET /reconciliations` lists flags (orderId, reason, status, createdAt, operatorId, note, resolvedAt) newest first, filtered by `?status` (open, resolved; another 400) and `?orderId` (not a UUID: none); `PATCH /reconciliations/{orderId}` resolves one for a `Bearer` operator token (else 401), recording the operator, the trimmed note and resolvedAt; another status 400; no flag 404 "Reconciliation flag not found"; the first resolver wins | admin reconciliations (ADM-4); capture `contracts/order-service/20261123` `http/recon-*.txt`, `resolve-*.txt` | `GET`/`PATCH /reconciliations` | order-service-rs |
| ORDER-F18 | Readiness follows Postgres (down: not ready within the probe, a read 500; liveness stays; Redis isn't checked); gshop's origin may call it from the browser: the preflight allows GET, POST, PATCH, PUT and DELETE with Content-Type and Authorization for any origin | the cluster's readiness probe, gshop; capture `contracts/order-service/20261123` `http/health-*.txt`, `get-500-postgres-down.txt`, `cors-*.txt` | `/health/ready`, `OPTIONS` | order-service-rs |

### Docs

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| ORDER-D1 | Swagger UI at `/docs/` loads `/docs/docs.yaml`, OpenAPI 3 describing exactly the Scala service's operations | Stage A decisions (D1); capture `contracts/order-service/20261123` `openapi.yaml` | `GET /docs/`, `/docs/docs.yaml` | order-service-rs |
| ORDER-D2 | `/docs/asyncapi.json` is AsyncAPI 3 sending OrderConfirmed, OrderPaymentFailed and OrderCancelled on `order-events`, receiving PaymentCaptured, PaymentAuthorizationExpired and PaymentFailed on `payment-events` and DispatchConfirmed and DispatchFailed on `fulfilment-events`, payloads' required fields as Scala's; its page at `/docs/asyncapi/` names them | Stage A decisions (D2); capture `contracts/order-service/20261123` `http/asyncapi-*.txt` | `GET /docs/asyncapi.json`, `/docs/asyncapi/` | order-service-rs |

### Observability

| Id | Behaviour | Consumer | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| ORDER-O1 | Logs as the log pipeline reads them: each JSON line starts `{"@timestamp"`, carries `level`, `message` and `logger_name`, and a traced request's lines its `trace_id` and `span_id` | `infra/k8s/observability/config/filebeat.yml`, `infra/k8s/observability/jobs/kibana-setup.yaml` | capture `contracts/order-service/20261123` `stdout.log` | a request with `traceparent` | — |
| ORDER-O2 | `checkout_outcome_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O3 | `db_client_connection_count`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O4 | `db_client_connection_pending_requests`, a gauge, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O5 | `db_client_connection_wait_time_seconds`, a histogram, labelled `db_client_connection_pool_name` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-pods.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O6 | `db_client_operation_duration_seconds`, a histogram, labelled `db_operation` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-data-stores.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O7 | `http_server_request_duration_seconds`, a histogram, labelled `http_request_method`, `http_response_status_code`, `http_route` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-checkout.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O8 | `orders_placed_total`, a counter | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O9 | `orders_status_time_in_state_seconds`, a histogram, labelled `status` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O10 | `orders_status_transitions_total`, a counter, labelled `from`, `to` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O11 | `purekafka_consumer_event_age_seconds`, a histogram, labelled `messaging_consumer_group_name` | `infra/k8s/observability/config/grafana/dashboards/1-Overview/gluon-christmas-rush.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-dispatch.json`, `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O12 | `purekafka_retry_attempts_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json`, `infra/k8s/observability/config/grafana/dashboards/3-Platform/gluon-kafka.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O13 | `purerest_circuit_breaker_state`, a gauge | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O14 | `purerest_retry_attempts_total`, a counter, labelled `outcome` | `infra/k8s/observability/config/grafana/dashboards/2-Services/gluon-service.json` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |
| ORDER-O15 | `reconciliation_flags_recorded_total`, a counter, labelled `reason` | `infra/k8s/observability/config/rules/reconciliation.yml` | capture `contracts/order-service/20261123` `metrics.txt` | the functional checks' traffic, then `GET /metrics` | — |

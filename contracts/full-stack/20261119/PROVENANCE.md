# Provenance — full-stack capture 20261119

Produced on the laptop by `CAPTURE.sh` (this directory; all-Rust prep P4):
`bin/run-acceptance` drove gshop in Chromium against `gluon-local` with all
eight services running their Scala images, and every artifact here was read
from that cluster afterwards.

```
gluon commit: 819cb4f72733fc7acbe147597ccf8f3e826e20c8 (dirty 3 files)
catalog-service commit: 2c21d921592ffcc9252b6f07b767abe94e1b78a2 (dirty 0 files)
cart-service commit: 5423e96977b9d38792611a83c1a43a39d199034a (dirty 1 files)
order-service commit: a664831438b8e8e660f5b44f7bedd3fdde7df8f6 (dirty 0 files)
inventory-service commit: b930b2c6d20e7d2a7c880785463a6c9d3a14429f (dirty 0 files)
payment-service commit: 8108158569eb13033bef9bed4ead16917e122fe9 (dirty 0 files)
notification-service commit: b60d4d78c547ce382fd4c9da2a4c56dab0c2fda5 (dirty 0 files)
user-service commit: c0544277592d9e35ae681af49ed5e2f08f9b7447 (dirty 0 files)
fulfilment-service commit: 4bff559230598fe21faa19613330d7fd34c2354d (dirty 0 files)
captured: 2026-11-19T22:24:59Z
acceptance exit: 0 —   53 passed (1.5m)
kubectl: Client Version: v1.33.1
java: openjdk version "25.0.3" 2026-04-21 LTS
node: v26.13.0
images:
  catalog-service: catalog-service:latest
  cart-service: cart-service:latest
  order-service: order-service:latest
  inventory-service: inventory-service:latest
  payment-service: payment-service:latest
  notification-service: notification-service:latest
  user-service: user-service:latest
  fulfilment-service: fulfilment-service:latest
```

## Contents

- `docs/<service>/` — `openapi.yaml` and `asyncapi.json` as the service served
  them, `status.txt` with each response's HTTP status (404: no AsyncAPI, as cart
  and catalog publish nothing)
- `http/before/`, `metrics/before/` — health and `/metrics` before the run
- `http/after/`, `metrics/after/` — the same after it
- `logs/<service>.log` — JSON logs since the run started
- `db/<service>-postgres/` — `schema.sql`, `rows.sql` (data-only inserts), `tables.txt`
- `redis/<service>-redis.txt` — per key: type, TTL, value
- `kafka/topics-list.txt`, `topics.txt`, `consumer-groups.txt`, `topics/<topic>.txt`
  (key, headers, value; internal `__*` and `connect-*` topics are listed, not dumped)
- `connectors/<name>-config.json`, `connectors/<name>-status.json`
- `acceptance.log`, `acceptance/playwright-report/`, `acceptance/coverage-matrix.md`

## Notes

- The acceptance run resets every database and cache and reseeds through the
  services' APIs (`bin/reset-data`), so every row, key and record here is
  throwaway demo data: `example.com` addresses, the published test passwords,
  fixed or random UUIDs.
- The acceptance result is the bar the Rust ports must meet; scenarios not in
  the suite are out of scope for this capture.
- Redacted: the home directory, the gluon path and private IPv4 addresses.

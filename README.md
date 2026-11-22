# gluon-contract

Black-box wire-contract harness for the [Gluon](https://github.com/beckfordp/gluon)
platform. It exercises every wire contract of a service — REST, docs, Postgres
schema and stored formats, outbox rows and the Kafka envelope, traces, metrics,
logs, runtime config — and checks each one for correctness, against any
implementation of that service.

First target: user-service; the second, notification-service (gluon ADR 0029),
arrives one check group at a time. A run judges one service (`--service`).
The reference is the specified contracts: the documented contracts, the
Scala-generated OpenAPI/AsyncAPI artifacts, the Scala repo's test suites and
`verify-*.sh` scripts, and behaviour captured from the Scala service on
request. The Rust port (`user-service-rs`) is judged
against them; the Scala service confirms them on the laptop. See
[ADR 0028](https://github.com/beckfordp/gluon/blob/main/docs/adr/0028-rust-port-spike-user-service.md)
for why, and gluon's `plans/rust-port/user-service/plan.md` for the order of work.

**Status:** the isolated-mode runner is built (RUST-1.2); user-service's
check groups are done (RUST-1.3 to RUST-6.x); the harness starts
notification-service too (RPN-3), whose groups arrive one session at a time:
its REST group (`checks/test_notification_rest_*.py`, RPN-4) is green against
notification-service-rs since RPN-5; its user-events group
(`checks/test_notification_user_events_*.py`, RPN-10) since RPN-11; each split by
kind, functional and wire (gluon all-Rust Stage A P0.2: 50/50); the audited send's
behaviours on user-events have their own group
(`checks/test_notification_user_events_sends_*.py`, RPN-11-audited, one
check per behaviour; the ninth, an unresolvable recipient, can't occur on
user-events and comes with order-events); see
[`conductor/tracks.md`](./conductor/tracks.md).

**Behaviours, not checks, are the measure.** [`docs/behaviours.md`](./docs/behaviours.md)
catalogues each service's behaviours in two layers, met in order: **functional**
(`NOTIF-F6`: what a caller or consumer observes; enough for the acceptance suite) and
**wire** (`NOTIF-W13`: identity with the Scala service on the wire). Each row says what
reaches it (a route or topic, its input, the evidence), or `none yet`. Checks cite the
rows they judge (`@pytest.mark.behaviour(...)`), acceptance scenarios tag the functional
rows they exercise (`@NOTIF-F16`; CI holds both to the catalogue), and gluon
`bin/verify-port` prints behaviours met per layer beside the check counts, counting
scenarios from an acceptance run against the port when given its report.
Catalogued so far: notification-service.

## Prerequisites

- [uv](https://docs.astral.sh/uv/) 0.9 — installs the pinned Python (3.13) and
  the locked dependencies
- PostgreSQL 16 binaries (`initdb`, `pg_ctl`, `createdb`): found through
  `pg_ctl` on the `PATH`, or set `CONTRACT_PG_BIN`. Isolated mode runs
  everything as local processes (no Docker). The tests use them too.
- To run checks: a build of the implementation under test
- Cluster mode (RUST-5.4, laptop only): the gluon-local cluster

No GitHub Packages token is needed.

## Commands

```
uv sync                                   # Python + locked dependencies
uv run pytest                             # the harness's own unit + integration tests
scripts/ci.sh                             # what CI runs: format, lint, types, tests
uv run python -m gluon_contract.notification_capture check [dir]   # a notification-service capture checked on its own
scripts/verify-check-group.sh checks/test_<group>.py --service NAME [--expect-green | --expect-red PATTERN]
scripts/verify-user-scala-confirmation.sh # the harness against the staged Scala service (laptop)
scripts/verify-cluster-mode.sh            # cluster mode against a started service (RUST-5.4)
```

Each track has a `scripts/verify-<track>.sh` that checks what the track set
out to do, reporting each result as it finds it. At archive what CI can run
moves into CI and the script goes (`conductor/workflow.md`).

## Running the contract checks

```
uv run pytest checks --service user-service --target-cmd "<command that starts the build under test>"
```

The first check that asks for the `harness` fixture starts, in a fresh work
directory: a throwaway PostgreSQL 16 cluster (the service's domain user and
database, password over TCP, `wal_level=logical`), an OTLP/HTTP stub for its
spans, then the build under test with the env-var contract (its ports,
`POSTGRES_*`, `OTEL_EXPORTER_OTLP_ENDPOINT`, and only `PATH`, `HOME`, `LANG`,
`TZ`, `JAVA_HOME` from your environment). Everything stops at the end of the
session, even after a failure.

### More than one service

A run judges one service: `--service` (`CONTRACT_SERVICE`), required: there
is no default service (gluon TD-44). What each service needs beyond Postgres and the OTLP stub is
its profile in `src/gluon_contract/services.py`, from its `application.conf`
and gluon `environments/local/<service>.values.yaml`:

| Service | Also started | Also in its env contract |
|---|---|---|
| `user-service` | — | — |
| `notification-service` | a Kafka broker (the CDC stack's jars) with `user-events`, `order-events`, `payment-events`, `fulfilment-events` created; a scriptable stub each for user-service and order-service | `KAFKA_BOOTSTRAP_SERVERS`, `USER_SERVICE_URL`, `ORDER_SERVICE_URL` |

The broker's jars are checked before anything starts (`CONTRACT_CDC_HOME`, default
where gluon `bin/sandbox-setup --only cdc` puts them). Checks reach them as
`harness.kafka` and `harness.stubs["<service>"]`.

A check module marked `pytest.mark.service("<name>")` is that service's
contract: a run for another service deselects it. The plugin runs unmarked
checks for any service, but CI requires every module in `checks/` to carry a
marker naming known services (`tests/unit/test_check_markers.py`); a check that
really is service-neutral names them all. notification-service's groups
arrive one session at a time, the first its REST group (RPN-4):

```
uv run pytest checks --service notification-service --target-cmd "<its build>"
```

runs `checks/test_notification_rest_*.py`,
`checks/test_notification_user_events_{functional,wire}.py` and
`checks/test_notification_user_events_sends_*.py` (fresh throwaway events, seeded
rows, Postgres stopped for the transient failure; it sorts after the user-events
group, whose capture replay it leaves untouched), and deselects every
user-service group. Nothing creates `sent_email` rows through the API, so the `/emails`
checks seed the table with the capture's own rows (`gluon_contract.sent_email`)
and expect the capture's answers; comparisons any service's checks can use are
in `gluon_contract.expect`.

The consumer groups (RPN-10 on) replay a topic's records as the capture
published them (`gluon_contract.notification_scenarios`, one table for every
topic) on `harness.kafka`, and each check waits until the service's consumer
group has committed past its record before looking at the outcome
(`gluon_contract.consumption`). A check that has all the contract it needs but
finds no consumer at all fails saying "not yet implemented"
(`gluon_contract.pending`): PENDING, which `check_report` prints as `pend` and
`scripts/verify-check-group.sh --expect-red "not yet implemented"` expects of a
group written before its feature. Any other red is a FAIL.

| Option | Variable | Default |
|---|---|---|
| `--service` | `CONTRACT_SERVICE` | required: `user-service` or `notification-service` |
| `--target-cmd` | `CONTRACT_TARGET_CMD` | required |
| `--target-cwd` | `CONTRACT_TARGET_CWD` | the current directory |
| `--target-name` | `CONTRACT_TARGET_NAME` | the command's first word |
| — | `CONTRACT_PG_BIN` | the directory of `pg_ctl` on the `PATH` |
| — | `CONTRACT_READINESS_PATH` | `/health/ready` |
| — | `CONTRACT_READINESS_DEADLINE` | `60` (seconds) |
| `--keep-artifacts` | `CONTRACT_KEEP_ARTIFACTS` | off: keep the work directory (target and Postgres logs, data) |

## Layout

- `src/gluon_contract/` — the harness: config, service profiles, env-var
  contract, throwaway Postgres, OTLP decoding and stub, target process, harness, `contracts/`
  rules, pytest wiring; notification-service's capture check and scenario
  table (`notification_capture`, `notification_scenarios`; RPN-1); its captured `sent_email` rows as
  seed data (`sent_email`) and response comparisons for any service (`expect`; RPN-4);
  replaying a topic and waiting for a consumer group (`consumption`), and what a
  PENDING check says (`pending`; RPN-10)
- `tests/unit/`, `tests/integration/` — the harness's own tests (CI runs
  both; the integration tests start local processes, including a stand-in
  target)
- `checks/` — the contract checks, one module per contract group (RUST-1.3
  onwards); always run by path
- `contracts/` — Scala-generated artifacts and captures from the laptop, each
  with a `PROVENANCE.md`
- `conductor/` — product, tech stack, workflow and tracks

# Plan — layered behaviour catalogue (gluon all-Rust prep P5)

Spec: [spec.md](./spec.md).

## Phase 1: Catalogue and its checker `[checkpoint: e47c28c]`

- [x] Task 1.1: `gluon_contract.behaviours` (parse, problems, tally, CLI) with unit tests, red first
- [x] Task 1.2: `docs/behaviours.md` seeded for notification-service; other sections stubbed
- [x] Task 1.3: `behaviour` marker registered; notification checks cite ids; CI test over the real catalogue; README

## Phase 2: Reports `[checkpoint: gluon bin/]`

- [x] Task 2.1: gluon `bin/verify-port` prints the tally (gluon commit); notification 38/38 with tally, user-service 128/128 without

## Archive (2026-11-19)

Done (gluon all-Rust prep P5): `docs/behaviours.md` (notification-service NOTIF-F1–F34,
W1–W23; "unresolved" on order-, payment-, fulfilment-events, not user-events; six
services' sections for the sandbox), `gluon_contract.behaviours`, every notification
check citing ids (`e47c28c`). An unknown-id citation seen red in CI's test. verify-port
notification-service: 38/38, `functional 15/34, wire 14/23 (not this session's bar),
not reachable yet 0`; user-service 128/128, no tally. `ci.sh` green (437 passed).

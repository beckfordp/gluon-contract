# Plan: observability kind

## Phase 1: Kind and consumers
- [x] Task: `behaviours.py` observability kind, Consumer column, consumer paths exist; tally
- [x] Task: `observability.py` (PromQL references, consumers, owed, missing) + unit tests
- [x] Task: unit check — metric rows equal owed families per service

## Phase 2: Rows and checks
- [x] Task: docs/behaviours.md kinds table and rules; O rows for 8 services
- [x] Task: `test_<short>_observability.py` for 8 services (metrics + logs)
- [x] Task: USER-W5 → USER-F14 (W6 stays wire: a switch resets the DB, nothing reads stored formats across implementations)
- [ ] Task: green against Scala (all 8), red against the 7 Rust ports without /metrics

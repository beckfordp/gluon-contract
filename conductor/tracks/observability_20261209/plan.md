# Plan: observability kind

## Phase 1: Kind and consumers
- [ ] Task: `behaviours.py` observability kind, Consumer column, consumer paths exist; tally
- [ ] Task: `observability.py` (PromQL references, consumers, owed, missing) + unit tests
- [ ] Task: unit check — metric rows equal owed families per service

## Phase 2: Rows and checks
- [ ] Task: docs/behaviours.md kinds table and rules; O rows for 8 services
- [ ] Task: `test_<short>_observability.py` for 8 services (metrics + logs)
- [ ] Task: USER-W5/W6 → functional
- [ ] Task: green against Scala (all 8), red against the 7 Rust ports without /metrics

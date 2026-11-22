# Spec — behaviour kinds F/D/W (gluon all-Rust Stage A P0.2)

## Overview
Three kinds of behaviour, classified in order (gluon `plans/private/retros/all-rust.md`,
Prompt A "Decisions"): needs sameness with Scala's bytes → **W** (wire, out of the bar);
documentation a person reads → **D** (docs); otherwise **F** (functional). The sandbox
found these late (~1.5 h of rework); here they come first.

## Functional requirements
1. `docs/behaviours.md` opens with a kinds table: kind, id, group, question, rationale,
   in the bar or not. `### Docs` layer, ids `<PREFIX>-D<n>`.
2. `gluon_contract.behaviours`: parse D rows; a wire row refines a functional or docs
   row of its service (or `—`).
3. CI rules (`problems`): a check cites rows of one kind only; a module named for a kind
   (`test_<short>_functional|docs|wire`) cites only that kind; scenarios cite F only
   (unchanged).
4. `tally`: functional, docs, wire (out of the bar), not reachable — one line.
5. notification-service checks regrouped into `test_notification_functional.py` and
   `test_notification_wire.py`; each mixed F+W check split into an F check (status,
   meaning, state) and a W check (bytes). Same assertions overall.
6. user-service catalogued: F and D rows from its checks and features, coarse W rows per
   topic (REST edges, outbox/CDC, schema, logs, metrics, traces, config, docs bytes); every
   check cites one kind. Module names kept (its groups are criteria needs).

## Acceptance criteria
- `uv run python -m gluon_contract.behaviours check` OK; `scripts/ci.sh` green.
- Unit tests seen red first for each new rule.
- Contract run for notification-service-rs and user-service-rs: same pass counts as
  before the regroup (split checks add to the total, none lost).

## Out of scope
Rows for the six unported services (their RED tracks); wire parity work.

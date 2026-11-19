# Spec — layered behaviour catalogue (gluon all-Rust prep P5)

## Why
RPN-11 retro (gluon `plans/private/retros/RPN-11.md`): checks were counted instead of
behaviours; one behaviour ("unresolved") couldn't occur on the topic its plan item
consumed; groups (by topic) and plan items (by mechanism) had no map between them.

## What
- `docs/behaviours.md`: one section per service, two tables.
  - **Functional `<SVC>-F<n>`**: what a caller or consumer observes (status and meaning,
    state change, event emitted), not its bytes. Source: acceptance scenario (`@US-…`),
    Scala test, ADR. This session's bar.
  - **Wire `<SVC>-W<n>`**: byte/field identity with Scala. Source: a capture. `refines`
    a functional id, or stands alone (observability).
  - Every row: **reachable via** (route or topic, the input that drives it, evidence:
    feature step or capture event) or `none yet — <item>` (the later item that makes it
    reachable). Rows grouped by layer, then topic/route; a mechanism spanning topics is a
    row under each.
- Checks cite ids: `@pytest.mark.behaviour("NOTIF-F3", …)` (registered marker).
- `gluon_contract.behaviours`: parses the catalogue and the checks' citations (`ast`,
  nothing imported); `problems()` (unit-tested in CI): ids unique and well-formed,
  `refines` names a functional id of the same service, every cited id exists, no check
  cites a `none yet` row, every check module of a catalogued service cites on every
  check; `tally(service, pytest -rA output)` → `functional 9/23, wire 3/12 (not this
  session's bar), not reachable yet 0` (a row is met when ≥1 check cites it and all
  citing checks passed). CLI: `python -m gluon_contract.behaviours tally SERVICE LOG`.
- Seed: notification-service — the RPN-11 nine split F/W with reachability; the
  "unresolved" cut fixed (rows under order-, payment-, fulfilment-events, from capture
  events 19, 32, 43); REST, user-events and the later topics' functional rows from
  us-27; wire rows from the capture and N3–N10. Other services: section headings with
  how to fill them in the sandbox (functional from acceptance features first).
- gluon `bin/verify-port` (no repo commit here): contract summary adds the tally line
  for a catalogued service.

## Out of scope
user-service's catalogue (its 128 checks and implicit behaviours stay as they are);
re-cutting gluon's notification plan RPN-12–15 (done in gluon alongside, plan text only).

## Done when
`scripts/ci.sh` green; `verify-port notification-service --only build contract` prints
the tally with 38/38 checks; `verify-port user-service --only contract` unchanged
(128/128, no tally); a check citing an unknown id or a `none yet` row fails CI (seen red).

# Spec — acceptance scenarios as behaviour evidence (gluon all-Rust prep P5b)

## Why
The all-Rust session goes acceptance first, but the tally counted only contract checks,
so six new ports would each need a harness profile and check groups before a functional
row could be met (owner, 2026-11-20: "let the tally count acceptance scenarios tagged
with F ids").

## What
- A scenario cites functional rows by tag, `@CART-F3`, on itself or its feature (gluon
  `tests/acceptance/features`). `scenarios()` reads them; `scenario_problems()` rejects
  an unknown id, a `none yet` row and a wire row. `check` adds them when the suite sits
  beside this repo; a CI test holds the real suite's tags (skipped when absent).
- `acceptance_outcomes(report)`: per id, each tagged test's pass (`status == "expected"`)
  from a Playwright JSON report; an outline's rows are a test each.
- `tally(..., acceptance)`: a row is met when a check or a scenario cites it and every
  citing check and scenario passed. No report → scenarios count for nothing (a run
  against Scala never meets a Rust port's rows). CLI: `tally SERVICE LOG [REPORT]`.
- gluon `bin/verify-port --acceptance REPORT` passes it on; tests/acceptance writes the
  JSON report and seeds NOTIF tags on us-27 (their own commits).

## Not
No acceptance run inside verify-port; no wire rows from scenarios.

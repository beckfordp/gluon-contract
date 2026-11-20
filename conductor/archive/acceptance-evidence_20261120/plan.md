# Plan — acceptance scenarios as behaviour evidence (gluon all-Rust prep P5b)

Spec: [spec.md](./spec.md).

## Phase 1: Scenarios cite, the tally counts them

- [x] Task 1.1: `scenarios`, `scenario_problems`, `acceptance_outcomes`, `tally(..., acceptance)`, CLI `[REPORT]`, unit tests red first
- [x] Task 1.2: `docs/behaviours.md` and README say how scenarios cite and when they count

## Phase 2: Wiring (other repos)

- [x] Task 2.1: tests/acceptance JSON reporter + NOTIF tags on us-27; gluon `verify-port --acceptance`

## Archive (2026-11-20)

Done (gluon all-Rust prep P5b, `69d204d`): scenarios cite functional rows by tag;
`scenario_problems` rejects unknown, none-yet and wire tags (a wire tag on us-27 seen red);
`acceptance_outcomes` reads a Playwright JSON report; `tally` counts it only when given.
tests/acceptance `3ea6560` (reporter, us-27 NOTIF tags); gluon `5a54f74` (`verify-port
--acceptance`). notification-service with a synthetic all-passed report: 38/38,
functional 22/34 (15 by checks); `ci.sh` green, 448 passed, 1 cluster-mode skip.

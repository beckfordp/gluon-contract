# Plan — behaviour kinds F/D/W (gluon all-Rust Stage A P0.2)

Spec: [spec.md](./spec.md).

## Phase 1: Kinds in the catalogue and its rules

- [x] Task 1.1: unit tests red: D rows parse, W refines F or D, one kind per check, kind-named module, tally line with docs
- [x] Task 1.2: `behaviours.py` green; kinds table at the top of `docs/behaviours.md`
- [x] Task: Conductor - User Manual Verification 'Phase 1' (Protocol in workflow.md)

## Phase 2: Checks regrouped and catalogued

- [x] Task 2.1: notification checks into functional/wire modules, mixed checks split
- [x] Task 2.2: user-service F/D/W rows; every user check cites one kind
- [x] Task 2.3: contract runs vs both Rust ports, counts compared with before
- [x] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md)

## Phase: Review Fixes

- [x] Task: Apply review suggestions 77ff031 (assert_same_meaning projected list items only; an object body was compared whole)

## Archive (2026-11-22)

Done (gluon all-Rust Stage A P0.2, `140fb79`): kinds F/D/W, kinds table, one kind per
check, kind-named modules; notification 38 → 50 checks (mixed checks split), 50/50 green
vs notification-service-rs, functional 15/34 and wire 14/23 as before; user-service
catalogued (F1–F13, D1–D2, W1–W13), 126/126 green, rows 13/13, 2/2, 13/13;
`test_user_docs` renamed `test_user_documentation`. CI 462 passed, 95.43%.
Review: one Low finding fixed (77ff031). Not done: user-service's pre-change count
(the baseline run hit a mid-edit conftest), so "same count" is notification's only.

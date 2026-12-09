# Plan — catalog contract catch-up

Spec: [spec.md](./spec.md).

## Phase 1: Capture
- [x] Task 1.1: `capture.sh` for ADM-12..18; capture `20261209`; drop `20261122` `ba35287`

## Phase 2: Rows and checks
- [x] Task 2.1: CATALOG rows F1, F4, F6, F8, F10 changed; F11–F14 added `48f3b11`
- [x] Task 2.2: checks — token on writes, changed checks, new checks; docs refs `48f3b11`; on Scala 39/41 (F9, D2 red by design: A10, A6); on catalog-service-rs 12 functional green, 26 red, all on new/changed rows
- [ ] Task: Conductor - User Manual Verification 'Phase 2' (Protocol in workflow.md): checks green against Scala; red only on new/changed rows against catalog-service-rs; CI green

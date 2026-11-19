# Plan — the audited send's behaviours as contract checks (gluon RPN-11-audited)

Spec: [spec.md](./spec.md). Each check first seen failing against a
notification-service-rs build without its behaviour (a mutant, not committed),
then green against the real build.

## Phase 1: The group `[checkpoint: de942fd]`

- [x] Task 1.1: The eight checks, their records and seeded rows; implicit behaviours N9, N10; README `de942fd`
- [x] Task 1.2: Red against mutants, green against the build `de942fd`

## Phase 2: Reports `[checkpoint: gluon scripts]`

- [x] Task 2.1: gluon's RPN-11 report names each behaviour's check; the scripts' "tests/contract unchanged" admits this track (gluon bin/, no repo commit)

## Archive (2026-11-18)

Done (gluon RPN-11-audited): `checks/test_notification_user_events_audited.py`,
eight checks, each first seen red against a notification-service-rs mutant
without its behaviour, then green (8/8); implicit behaviours N9, N10; README.
verify-port notification-service: 38/38 (rest 24/24, user_events 6/6,
user_events_audited 8/8). Behaviour 8 waits for the order-events group. gluon's
RPN-11 report names each behaviour's check; its and the cleanup's "tests/contract
unchanged" now mean "not changed before this track". Acceptance: gluon
`bin/verify-complete-RPN-11.sh`.

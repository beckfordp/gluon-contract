# Spec — the audited send's behaviours as contract checks

Track `audited-send-checks_20261118`, gluon **RPN-11-audited**. Owner,
2026-11-18: the count is of behaviours identifiable from the contract, one
behaviour per check (product-guidelines), as user-service's 128 are; a behaviour
already inside another check is counted again.

notification-service-rs implements the audited send's nine behaviours (RPN-11,
its `tests/audited_send.rs`); the user-events group checks 2, 4 and 5 inside its
welcome and repeated-event checks. This track adds a group of their own,
`checks/test_notification_user_events_audited.py`, driven on user-events with
fresh throwaway ids (product-guidelines "Test data"), seeded rows where a
behaviour needs a prior state, and Postgres stopped for the transient failure.

| # | Check | Reference |
|---|---|---|
| 1 | `test_a_new_event_is_claimed_before_it_is_sent` | Scala EmailClientSuite "the audited client inserts pending, sends, then marks sent", SentEmailStorePostgresSuite "claim inserts a pending row"; capture db/sent-email.jsonl |
| 2 | `test_a_carried_address_is_used_without_a_lookup` | docs/system-design "Consume-time lookups (ADM-3)"; ADR 0025; capture requests.jsonl |
| 3 | `test_the_resolved_recipient_is_recorded` | EmailClientSuite "a resolved recipient is persisted before the send"; SentEmailStorePostgresSuite "markResolved records attribution"; ADR 0025 (`recipient_email`) |
| 4 | `test_a_sent_email_is_marked_sent_with_sent_at` | SentEmailStorePostgresSuite "markSent records the sent timestamp"; capture db/sent-email.jsonl |
| 5 | `test_a_duplicate_of_a_sent_event_is_not_sent_again` | EmailClientSuite "does not send a duplicate sent event again"; SentEmailStorePostgresSuite "claim is a duplicate once the row is sent"; ADR 0025 (the `source_event_id` claim) |
| 6 | `test_a_duplicate_of_an_unresolved_event_is_not_sent_again` | SentEmailStorePostgresSuite "markUnresolved is terminal and reported as a duplicate"; ADR 0025; system-design (`unresolved` terminal) |
| 7 | `test_a_pending_or_failed_row_is_retried_on_redelivery` | SentEmailStorePostgresSuite "claim reuses a pending row", "claim retries a failed row, clearing the failure"; system-design (`failed` retryable) |
| 9 | `test_a_transient_failure_is_retried_then_dead_lettered` | ADR 0010 (bounded retry, then `<topic>-dlq`); EmailClientSuite "marks failed and rethrows" |

Behaviour 8 (an unresolvable recipient is marked `unresolved`) can't occur on
user-events: `UserRegistered` always carries its address, so nothing is looked up.
It comes with the order-events group (capture events 019, 032, 043).

Not documented (docs/implicit-behaviours.md, N9/N10): the claim before the send;
a `pending` row reused on redelivery.

Acceptance: gluon `bin/verify-complete-RPN-11.sh` (written first).

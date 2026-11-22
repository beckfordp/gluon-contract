# SPDX-License-Identifier: MIT

"""notification-service's audited send on user-events, wire (gluon RPN-11; all-Rust
Stage A P0.2): how the Scala service writes the row, beyond what a caller sees. The
functional half is `test_notification_user_events_sends_functional.py`.
"""

import pytest
from notification_support import GROUP, TOPIC, Registration

from gluon_contract.consumption import replay
from gluon_contract.harness import Harness
from gluon_contract.postgres import connect
from gluon_contract.sent_email import SentEmailRow, rows

pytestmark = pytest.mark.service("notification-service")
"""notification-service's contract: deselected in a run for another service (RPN-3)."""


@pytest.fixture(scope="module")
def first_row(harness: Harness) -> SentEmailRow:
    """A fresh welcome, delivered once: its row once the group has committed past it."""
    assert harness.kafka is not None, "notification-service's harness starts a broker"
    welcome = Registration.fresh()
    replay(harness.kafka, TOPIC, GROUP, [welcome.scenario("a fresh welcome")]).consumed(0)
    with connect(harness.postgres.endpoint) as connection:
        found = rows(connection, source_event_id=welcome.event_id)
    assert len(found) == 1, f"{len(found)} rows for event {welcome.event_id}: {found}"
    return found[0]


@pytest.mark.behaviour("NOTIF-W12")
def test_a_new_event_is_claimed_before_it_is_sent(first_row: SentEmailRow) -> None:
    """A new event is claimed first, a `pending` row, and marked sent after the send:
    the row is created before it is sent, by separate writes.

    Source: notification-service EmailClientSuite ("the audited client inserts pending,
    sends, then marks sent") and SentEmailStorePostgresSuite ("claim inserts a pending
    row"); capture db/sent-email.jsonl (every sent row's created_at precedes its sent_at).
    Not documented: docs/implicit-behaviours.md N9.
    """
    row = first_row
    assert row.sent_at is not None, f"not sent: {row}"
    assert row.created_at < row.sent_at, (
        f"claimed at {row.created_at}, sent at {row.sent_at}: the claim must come first"
    )

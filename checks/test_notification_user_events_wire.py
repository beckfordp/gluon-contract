# SPDX-License-Identifier: MIT

"""notification-service's user-events consumer, wire (gluon RPN-10; ADR 0029; all-Rust
Stage A P0.2): the rows and dead letters it makes, byte for byte as the Scala service's
in the capture `contracts/notification-service/20261111`. Out of the all-Rust bar; the
functional half is `test_notification_user_events_functional.py`, judging the same
replay (`replayed`, checks/conftest.py).
"""

from typing import Any

import psycopg
import pytest

from gluon_contract.consumption import Replay
from gluon_contract.harness import Harness
from gluon_contract.notification_capture import row_differences
from gluon_contract.notification_scenarios import event_id
from gluon_contract.sent_email import rows

pytestmark = pytest.mark.service("notification-service")
"""notification-service's contract: deselected in a run for another service (RPN-3)."""

DLQ = "user-events-dlq"

type Db = psycopg.Connection[tuple[Any, ...]]


@pytest.mark.behaviour("NOTIF-W13")
def test_the_welcome_row_is_the_captured_one(replayed: Replay, db: Db) -> None:
    """The welcome row equals the capture's, ids and times aside.

    Source: capture db/sent-email.jsonl (user-events' "welcome email" row).
    """
    expected = replayed.consumed(0).scenario.row
    assert expected is not None
    found = rows(db, source_event_id=event_id(1))
    assert len(found) == 1, f"{len(found)} rows for the welcome event: {found}"
    assert row_differences(expected, found[0]) == []


@pytest.mark.parametrize("index", [3, 4], ids=["envelope", "payload"])
@pytest.mark.behaviour("NOTIF-W14")
def test_a_dead_letter_is_the_record_unchanged(
    harness: Harness, replayed: Replay, index: int
) -> None:
    """An undecodable envelope (`{not json`) and payload (a UserRegistered without
    `email`) each go to user-events-dlq as they came: key, value, no headers.

    Source: capture kafka/user-events-dlq.txt (both dead letters, NO_HEADERS); ADR 0010.
    """
    sent = replayed.consumed(index).scenario
    assert harness.kafka is not None
    found = [r for r in harness.kafka.records_now(DLQ) if r.value == sent.value]
    assert [(r.key, r.value, r.headers) for r in found] == [(sent.key, sent.value, {})]

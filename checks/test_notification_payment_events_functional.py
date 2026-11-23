# SPDX-License-Identifier: MIT

"""notification-service's payment-events consumer, functional (gluon all-Rust Stage A,
notification): the payment received and payment failed emails, found through the order.

Expectations come from the reference: the capture `contracts/notification-service/20261111`
(`CAPTURE.sh`'s payment-events records ev 30-34, `db/sent-email.jsonl`,
`kafka/payment-events-dlq.txt`) as `gluon_contract.notification_scenarios` holds it, and
ADR 0025 (recipients). user-service and order-service answer as the capture's `stub.py`
did (`callees_as_captured`). The records carry the capture's event ids; their rows are
deleted first.
"""

from collections.abc import Iterator

import pytest
from notification_support import (
    Db,
    assert_sent,
    assert_unresolved,
    callees_as_captured,
    dead_lettered,
    replay_topic,
    row_of,
)

from gluon_contract.consumption import Replay
from gluon_contract.harness import Harness
from gluon_contract.notification_scenarios import (
    ADA,
    GUEST,
    O_GONE,
    SUBJECTS,
    event_id,
    scenarios,
)
from gluon_contract.postgres import connect
from gluon_contract.sent_email import rows

pytestmark = pytest.mark.service("notification-service")

TOPIC = "payment-events"


@pytest.fixture(scope="module")
def payments(harness: Harness) -> Iterator[Replay]:
    """The capture's five payment-events records, the callees answering as captured."""
    with connect(harness.postgres.endpoint) as db, callees_as_captured(harness):
        yield replay_topic(harness, db, TOPIC, scenarios(TOPIC))


@pytest.mark.behaviour("NOTIF-F26")
def test_a_payment_captured_sends_the_payment_received_email(payments: Replay, db: Db) -> None:
    """PaymentCaptured: "Your payment was received" to the order's customer, saying how
    much.

    Source: capture ev 30 and its row in db/sent-email.jsonl.
    """
    payments.consumed(0)
    row = row_of(db, 30)
    assert_sent(row, SUBJECTS["PaymentCaptured"], ADA)
    assert "$49.99" in row.body, row.body


@pytest.mark.behaviour("NOTIF-F27")
def test_a_payment_failed_sends_the_payment_failed_email(payments: Replay, db: Db) -> None:
    """PaymentFailed: "We couldn't take your payment" to the order's customer, with the
    reason recorded.

    Source: capture ev 31 and its row.
    """
    payments.consumed(1)
    row = row_of(db, 31)
    assert_sent(row, SUBJECTS["PaymentFailed"], ADA)
    assert row.reason == "capture_failed", row


@pytest.mark.behaviour("NOTIF-F28")
def test_an_order_order_service_does_not_know_is_unresolved(payments: Replay, db: Db) -> None:
    """PaymentCaptured for an order order-service answers 404 for: the row is
    `unresolved` (`unknown_order:…`), nothing sent.

    Source: capture ev 32 and its row; ADR 0025.
    """
    payments.consumed(2)
    assert_unresolved(row_of(db, 32), f"unknown_order:{O_GONE}")


@pytest.mark.behaviour("NOTIF-F29")
def test_a_guests_order_is_emailed_to_the_guest_address(payments: Replay, db: Db) -> None:
    """PaymentCaptured for an order whose customer user-service doesn't know: the email
    goes to the order's guest address.

    Source: capture ev 33 and its row; ADR 0025.
    """
    payments.consumed(3)
    assert_sent(row_of(db, 33), SUBJECTS["PaymentCaptured"], GUEST)


@pytest.mark.behaviour("NOTIF-F30")
def test_an_unrelated_payment_event_is_skipped(harness: Harness, payments: Replay, db: Db) -> None:
    """PaymentAuthorized has no email: no row, nothing dead-lettered.

    Source: capture ev 34 (neither db/sent-email.jsonl nor kafka/payment-events-dlq.txt
    holds it).
    """
    record = payments.consumed(4)
    assert rows(db, source_event_id=event_id(34)) == []
    assert dead_lettered(harness, record.scenario) == []

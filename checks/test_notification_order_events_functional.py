# SPDX-License-Identifier: MIT

"""notification-service's order-events consumer, functional (gluon all-Rust Stage A,
notification): the order confirmed, payment failed and cancelled emails, the recipient
found through user-service with the order's guest email as fallback, and a lookup
failing transiently.

Expectations come from the reference: the capture `contracts/notification-service/20261111`
(`CAPTURE.sh`'s order-events records ev 10-22 and 50, `db/sent-email.jsonl`,
`kafka/order-events-dlq.txt`, `requests.jsonl`) as `gluon_contract.notification_scenarios`
holds it; ADR 0025 (recipients), ADR 0010 (bounded retry, then the DLQ) and
docs/system-design.md "Consume-time lookups (ADM-3)". user-service and order-service
answer as the capture's `stub.py` did (`callees_as_captured`). The records carry the
capture's event ids; their rows are deleted first. Ev 19 is delivered a second time
(F22) before ev 50, the always-failing lookup, which opens user-client's breaker: its
check waits until lookups work again, so the modules after it see user-service answering.
"""

import json
import time
import uuid
from collections.abc import Iterator

import pytest
from notification_support import (
    Db,
    assert_sent,
    assert_unresolved,
    callees_as_captured,
    captured_body,
    dead_lettered,
    redelivered,
    replay_topic,
    row_of,
)

from gluon_contract.consumption import Replay
from gluon_contract.harness import Harness
from gluon_contract.notification_scenarios import (
    ADA,
    BREAKER_OPEN,
    GUEST,
    O_CUST,
    SUBJECTS,
    U_FLAKY,
    U_GONE,
    U_OK,
    Scenario,
    event_id,
    scenarios,
)
from gluon_contract.postgres import connect
from gluon_contract.sent_email import rows

pytestmark = pytest.mark.service("notification-service")

TOPIC = "order-events"
RECORDS = (*scenarios(TOPIC)[:-1], redelivered(scenarios(TOPIC)[9]), scenarios(TOPIC)[-1])
"""The capture's records, ev 19 (index 9) again at 13, ev 50 last (14)."""
REDELIVERED, FLAKY = 13, 14

RECOVERS_WITHIN_S = 60.0
"""How long the outage check waits for user-client's breaker (5 failures, 30 s) to let a
lookup through again."""


@pytest.fixture(scope="module")
def orders(harness: Harness) -> Iterator[Replay]:
    """The capture's order-events records, the callees answering as captured."""
    with connect(harness.postgres.endpoint) as db, callees_as_captured(harness):
        yield replay_topic(harness, db, TOPIC, RECORDS)


@pytest.mark.behaviour("NOTIF-F16")
def test_an_order_confirmed_sends_the_confirmation(orders: Replay, db: Db) -> None:
    """OrderConfirmed: "Your order is confirmed" to the customer user-service knows.

    Source: capture ev 10 and its row in db/sent-email.jsonl.
    """
    orders.consumed(0)
    row = row_of(db, 10)
    assert_sent(row, SUBJECTS["OrderConfirmed"], ADA)
    assert (row.customer_id, row.order_id) == (U_OK, O_CUST), row


@pytest.mark.behaviour("NOTIF-F17")
def test_an_order_payment_failed_sends_the_payment_problem(orders: Replay, db: Db) -> None:
    """OrderPaymentFailed: "We couldn't process your payment", the reason recorded.

    Source: capture ev 11 and its row.
    """
    orders.consumed(1)
    row = row_of(db, 11)
    assert_sent(row, SUBJECTS["OrderPaymentFailed"], ADA)
    assert row.reason == "capture_failed", row


@pytest.mark.behaviour("NOTIF-F18")
@pytest.mark.parametrize(
    ("index", "n", "reason"),
    [
        (2, 12, "customer"),
        (3, 13, "auth_expired"),
        (4, 14, "stale"),
        (5, 15, "operator"),
        (6, 16, None),
        (7, 17, "meteor"),
    ],
    ids=["customer", "auth_expired", "stale", "operator", "none", "unknown"],
)
def test_an_order_cancelled_says_why(
    orders: Replay, db: Db, index: int, n: int, reason: str | None
) -> None:
    """OrderCancelled: "Your order was cancelled", its copy saying why as the capture's
    did (no reason or one it doesn't know: the plain sentence).

    Source: capture ev 12-17 and their rows; us-27 "The cancellation email says why".
    """
    orders.consumed(index)
    row = row_of(db, n)
    assert_sent(row, SUBJECTS["OrderCancelled"], ADA)
    assert row.reason == reason, row
    assert row.body == captured_body(n)


@pytest.mark.behaviour("NOTIF-F19")
def test_a_customer_user_service_does_not_know_gets_the_guest_email(orders: Replay, db: Db) -> None:
    """user-service answers 404 for the customer: the email goes to the order's guest
    address.

    Source: capture ev 18 and its row; ADR 0025.
    """
    orders.consumed(8)
    assert_sent(row_of(db, 18), SUBJECTS["OrderConfirmed"], GUEST)


@pytest.mark.behaviour("NOTIF-F20")
def test_a_customer_id_user_service_rejects_gets_the_guest_email(orders: Replay, db: Db) -> None:
    """user-service answers 400 for a malformed customer id: the guest address, too.

    Source: capture ev 20 and its row; ADR 0025.
    """
    orders.consumed(10)
    assert_sent(row_of(db, 20), SUBJECTS["OrderConfirmed"], GUEST)


@pytest.mark.behaviour("NOTIF-F21")
def test_no_recipient_at_all_is_unresolved(orders: Replay, db: Db) -> None:
    """Neither user-service nor the order has an address: the row is `unresolved`
    (`unknown_customer:…`), nothing sent.

    Source: capture ev 19 and its row; Scala EmailClientSuite.
    """
    orders.consumed(9)
    assert_unresolved(row_of(db, 19), f"unknown_customer:{U_GONE}")


@pytest.mark.behaviour("NOTIF-F22")
def test_a_redelivered_unresolved_event_is_not_sent_again(orders: Replay, db: Db) -> None:
    """Ev 19 delivered again: still its one row, still `unresolved` as first written.

    Source: Scala EmailClientSuite (a duplicate of an unresolved row).
    """
    orders.consumed(9)
    first = row_of(db, 19)
    orders.consumed(REDELIVERED)
    again = row_of(db, 19)
    assert again == first


@pytest.mark.behaviour("NOTIF-F23")
def test_an_unrelated_order_event_is_skipped(harness: Harness, orders: Replay, db: Db) -> None:
    """OrderCreated has no email: no row, nothing dead-lettered.

    Source: capture ev 21 (in neither db/sent-email.jsonl nor kafka/order-events-dlq.txt).
    """
    record = orders.consumed(11)
    assert rows(db, source_event_id=event_id(21)) == []
    assert dead_lettered(harness, record.scenario) == []


@pytest.mark.behaviour("NOTIF-F24")
def test_an_undecodable_order_event_is_dead_lettered(
    harness: Harness, orders: Replay, db: Db
) -> None:
    """An OrderConfirmed without `customerId`: dead-lettered once on order-events-dlq as
    it came, no row.

    Source: capture ev 22; kafka/order-events-dlq.txt; ADR 0010.
    """
    record = orders.consumed(12)
    assert len(dead_lettered(harness, record.scenario)) == 1
    assert rows(db, source_event_id=event_id(22)) == []


@pytest.mark.behaviour("NOTIF-F25")
def test_a_lookup_failing_transiently_fails_the_row_and_dead_letters(
    harness: Harness, orders: Replay, db: Db
) -> None:
    """user-service answers 500 every time: the lookup is retried, user-client's breaker
    opens, the row is `failed` (`Circuit breaker is open`) and the record dead-lettered.

    Source: capture ev 50, its row, kafka/order-events-dlq.txt and requests.jsonl (five
    GET /users/3333…); docs/system-design.md "Consume-time lookups (ADM-3)".
    """
    record = orders.consumed(FLAKY)
    try:
        row = row_of(db, 50)
        seen = (row.status, row.error, row.recipient_email, row.sent_at)
        assert seen == ("failed", BREAKER_OPEN, None, None), row
        assert row.failed_at is not None, row
        assert len(dead_lettered(harness, record.scenario)) == 1
        stub = harness.stubs["user-service"]
        asked = [r for r in stub.requests() if r.path == f"/users/{U_FLAKY}"]
        assert len(asked) > 1, f"not retried: {len(asked)} lookups"
    finally:
        recovered(harness, db)


def recovered(harness: Harness, db: Db) -> None:
    """Waits until a fresh OrderConfirmed for the known customer is sent: the breaker has
    let a lookup through again.

    Raises:
        AssertionError: none sent within RECOVERS_WITHIN_S.
    """
    deadline = time.monotonic() + RECOVERS_WITHIN_S
    with callees_as_captured(harness):
        while True:
            fresh = str(uuid.uuid4())
            value = json.dumps(
                {
                    "eventId": fresh,
                    "eventType": "OrderConfirmed",
                    "timestamp": "2026-11-23T12:00:00Z",
                    "source": "contract",
                    "correlationId": O_CUST,
                    "payload": {
                        "orderId": O_CUST,
                        "customerId": U_OK,
                        "timestamp": "2026-11-23T12:00:00Z",
                    },
                }
            )
            probe = Scenario(TOPIC, O_CUST, value, "a lookup after the outage")
            replay_topic(harness, db, TOPIC, [probe]).consumed(0)
            if [r.status for r in rows(db, source_event_id=fresh)] == ["sent"]:
                return
            if time.monotonic() >= deadline:
                raise AssertionError(f"no lookup worked within {RECOVERS_WITHIN_S:g}s")
            time.sleep(2.0)

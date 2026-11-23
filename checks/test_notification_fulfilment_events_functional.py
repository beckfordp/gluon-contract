# SPDX-License-Identifier: MIT

"""notification-service's fulfilment-events consumer, functional (gluon all-Rust Stage A,
notification): the shipped and failed-dispatch emails, found through the order.

Expectations come from the reference: the capture `contracts/notification-service/20261111`
(`CAPTURE.sh`'s fulfilment-events records ev 40-43, `db/sent-email.jsonl`,
`kafka/fulfilment-events-dlq.txt`) as `gluon_contract.notification_scenarios` holds it,
and ADR 0025 (recipients). user-service and order-service answer as the capture's
`stub.py` did (`callees_as_captured`). The records carry the capture's event ids; their
rows are deleted first.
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
    SUBJECTS,
    U_GONE,
    event_id,
    scenarios,
)
from gluon_contract.postgres import connect
from gluon_contract.sent_email import rows

pytestmark = pytest.mark.service("notification-service")

TOPIC = "fulfilment-events"


@pytest.fixture(scope="module")
def dispatches(harness: Harness) -> Iterator[Replay]:
    """The capture's four fulfilment-events records, the callees answering as captured."""
    with connect(harness.postgres.endpoint) as db, callees_as_captured(harness):
        yield replay_topic(harness, db, TOPIC, scenarios(TOPIC))


@pytest.mark.behaviour("NOTIF-F31")
def test_a_dispatch_confirmed_sends_the_shipped_email(dispatches: Replay, db: Db) -> None:
    """DispatchConfirmed for a guest's order: "Your order has shipped" to the guest
    address found through the order, giving the tracking number.

    Source: capture ev 40 and its row in db/sent-email.jsonl.
    """
    dispatches.consumed(0)
    row = row_of(db, 40)
    assert_sent(row, SUBJECTS["DispatchConfirmed"], GUEST)
    assert "TRK-123456789" in row.body, row.body


@pytest.mark.behaviour("NOTIF-F32")
def test_a_dispatch_failed_sends_the_failed_dispatch_email(dispatches: Replay, db: Db) -> None:
    """DispatchFailed: "We couldn't ship your order" to the order's customer, with the
    reason recorded and given.

    Source: capture ev 41 and its row.
    """
    dispatches.consumed(1)
    row = row_of(db, 41)
    assert_sent(row, SUBJECTS["DispatchFailed"], ADA)
    assert row.reason == "carrier_unavailable", row
    assert "carrier_unavailable" in row.body, row.body


@pytest.mark.behaviour("NOTIF-F33")
def test_a_dispatch_without_items_is_dead_lettered(
    harness: Harness, dispatches: Replay, db: Db
) -> None:
    """A DispatchConfirmed without `items` can't be decoded: dead-lettered once on
    fulfilment-events-dlq as it came, no row.

    Source: capture ev 42; kafka/fulfilment-events-dlq.txt; ADR 0010.
    """
    record = dispatches.consumed(2)
    assert len(dead_lettered(harness, record.scenario)) == 1
    assert rows(db, source_event_id=event_id(42)) == []


@pytest.mark.behaviour("NOTIF-F34")
def test_a_customer_nobody_knows_is_unresolved(dispatches: Replay, db: Db) -> None:
    """DispatchFailed for an order whose customer user-service doesn't know and that has
    no guest email: the row is `unresolved` (`unknown_customer:…`), nothing sent.

    Source: capture ev 43 and its row.
    """
    dispatches.consumed(3)
    assert_unresolved(row_of(db, 43), f"unknown_customer:{U_GONE}")

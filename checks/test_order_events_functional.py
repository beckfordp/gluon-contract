# SPDX-License-Identifier: MIT

"""order-service, its consumers, functional (gluon all-Rust Stage A, order): what
`payment-events` and `fulfilment-events` do to an order — the status each moves it to, the
`OrderConfirmed` / `OrderPaymentFailed` / `OrderCancelled` it writes to the outbox, the
release it asks inventory for, the reconciliation flags a contradiction raises — what it
skips, what it dead-letters, and an operator resolving a flag.

Expectations come from the reference: the capture `contracts/order-service/20261123`
(`db/*.txt`, `kafka/*.txt`, `http/recon-*.txt`, `resolve-*.txt`) and the Scala
`PaymentEventConsumer`, `FulfilmentEventConsumer`, `OrderLifecycle`. Each check starts
with a checkout, a route the skeleton doesn't serve, so a skeleton is red for its 404.
"""

from datetime import datetime

import pytest
from order_support import (
    FULFILMENT_EVENTS,
    MISSING,
    OPERATOR,
    PAYMENT_EVENTS,
    TOKEN,
    Db,
    audit,
    cancel,
    capture_failed,
    captured,
    dead_letters,
    dispatch_failed,
    dispatched,
    envelope,
    event_types,
    expired,
    flags,
    order_id,
    outbox,
    placed,
    reasons,
    release_unavailable,
    releases,
    sent,
    status_of,
    stub,
)
from support import JSON, answered, call

from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse

pytestmark = pytest.mark.service("order-service")
"""order-service's contract: deselected in a run for another service (RPN-3)."""


@pytest.mark.behaviour("ORDER-F11")
def test_payment_captured_confirms_an_authorized_or_dispatched_order(
    harness: Harness, db: Db
) -> None:
    """`authorized` → `confirmed`, and `dispatched` → `confirmed`, each writing one
    `OrderConfirmed` {orderId, customerId, timestamp} keyed and correlated by the order.

    Source: capture db/orders-after-events.txt, db/outbox.txt (E1, E2).
    """
    order = placed(harness)
    sent(harness, PAYMENT_EVENTS, order["id"], captured(order["id"]))
    assert status_of(harness, order["id"]) == "confirmed"
    (row,) = outbox(db, order["id"])
    assert (row["aggregate_id"], row["correlation_id"]) == (order["id"], order["id"])
    assert (row["envelope"]["eventType"], row["envelope"]["source"]) == (
        "OrderConfirmed",
        "order-service",
    )
    payload = row["envelope"]["payload"]
    assert set(payload) == {"orderId", "customerId", "timestamp"}
    assert (payload["orderId"], payload["customerId"]) == (order["id"], order["customerId"])
    datetime.fromisoformat(payload["timestamp"])
    shipped = order_id(harness)
    sent(harness, FULFILMENT_EVENTS, shipped, dispatched(shipped))
    assert status_of(harness, shipped) == "dispatched"
    sent(harness, PAYMENT_EVENTS, shipped, captured(shipped))
    assert status_of(harness, shipped) == "confirmed"
    assert event_types(db, shipped) == ["OrderConfirmed"]


@pytest.mark.behaviour("ORDER-F12")
def test_payment_failed_fails_the_order_and_flags_it(harness: Harness, db: Db) -> None:
    """`payment_failed`, one `OrderPaymentFailed` {orderId, customerId, reason, timestamp},
    and an open flag with the reason.

    Source: capture db/*.txt (E3).
    """
    order = placed(harness)
    sent(harness, PAYMENT_EVENTS, order["id"], capture_failed(order["id"]))
    assert status_of(harness, order["id"]) == "payment_failed"
    (row,) = outbox(db, order["id"])
    assert row["envelope"]["eventType"] == "OrderPaymentFailed"
    payload = row["envelope"]["payload"]
    assert set(payload) == {"orderId", "customerId", "reason", "timestamp"}
    assert (payload["orderId"], payload["customerId"], payload["reason"]) == (
        order["id"],
        order["customerId"],
        "capture_declined",
    )
    (flag,) = flags(harness, order["id"])
    assert (flag["reason"], flag["status"]) == ("capture_declined", "open")


@pytest.mark.behaviour("ORDER-F13")
def test_an_expired_authorization_cancels_the_order_as_the_system(harness: Harness, db: Db) -> None:
    """`cancelled`, one `OrderCancelled` with reason `auth_expired` and actor system
    `payment-service`, and its audit.

    Source: capture db/outbox.txt, db/cancellation-audit.txt (E4).
    """
    order = placed(harness)
    sent(harness, PAYMENT_EVENTS, order["id"], expired(order["id"]))
    assert status_of(harness, order["id"]) == "cancelled"
    (row,) = outbox(db, order["id"])
    assert row["envelope"]["eventType"] == "OrderCancelled"
    payload = row["envelope"]["payload"]
    assert (payload["orderId"], payload["customerId"], payload["reason"]) == (
        order["id"],
        order["customerId"],
        "auth_expired",
    )
    assert payload["actor"] == {"type": "system", "id": "payment-service"}
    assert audit(db, order["id"]) == ("system", "payment-service", "auth_expired")


@pytest.mark.behaviour("ORDER-F14")
def test_dispatch_moves_the_order_and_a_failure_releases_its_stock(
    harness: Harness, db: Db
) -> None:
    """DispatchConfirmed: `dispatched`; DispatchFailed: `dispatch_failed` and one release;
    neither writes an event.

    Source: capture db/*.txt (E2, E5), stubs/inventory-service.txt.
    """
    shipped = order_id(harness)
    sent(harness, FULFILMENT_EVENTS, shipped, dispatched(shipped))
    assert status_of(harness, shipped) == "dispatched"
    failed = order_id(harness)
    sent(harness, FULFILMENT_EVENTS, failed, dispatch_failed(failed))
    assert status_of(harness, failed) == "dispatch_failed"
    assert releases(harness, failed) == 1
    assert releases(harness, shipped) == 0
    assert event_types(db, shipped) == event_types(db, failed) == []
    assert flags(harness, failed) == []


@pytest.mark.behaviour("ORDER-F14")
def test_a_failed_release_after_a_dispatch_failure_flags_the_order(harness: Harness) -> None:
    """inventory answering 503 to the release: `dispatch_failed` still, and a flag "inventory
    release failed after DispatchFailed: …".

    Source: capture db/reconciliation.txt (E9).
    """
    order = order_id(harness)
    with stub(harness, "inventory-service").answering_writes(release_unavailable):
        sent(harness, FULFILMENT_EVENTS, order, dispatch_failed(order))
    assert status_of(harness, order) == "dispatch_failed"
    (reason,) = reasons(harness, order)
    assert reason.startswith("inventory release failed after DispatchFailed: "), reason


@pytest.mark.behaviour("ORDER-F15")
@pytest.mark.parametrize(
    ("first", "then", "status", "reason"),
    [
        ("cancel", "dispatched", "cancelled", "DispatchConfirmed rejected from cancelled"),
        (
            "captured",
            "expired",
            "confirmed",
            "PaymentAuthorizationExpired rejected from confirmed",
        ),
        ("dispatched", "dispatch_failed", "dispatched", "DispatchFailed rejected from dispatched"),
        ("captured", "capture_failed", "confirmed", "PaymentFailed rejected from confirmed"),
    ],
)
def test_an_event_the_status_doesnt_allow_flags_the_order_once(
    harness: Harness, db: Db, first: str, then: str, status: str, reason: str
) -> None:
    """The status stands, nothing more is written, and one flag "<eventType> rejected from
    <status>", however often it comes.

    Source: capture db/reconciliation.txt (E6, E8, E10); Scala logOutcome,
    reconcileIfContradiction.
    """
    order = order_id(harness)
    apply(harness, order, first)
    written = event_types(db, order)
    apply(harness, order, then)
    apply(harness, order, then)
    assert status_of(harness, order) == status
    assert event_types(db, order) == written
    assert reasons(harness, order) == [reason]


EVENTS = {
    "captured": (PAYMENT_EVENTS, captured),
    "capture_failed": (PAYMENT_EVENTS, capture_failed),
    "expired": (PAYMENT_EVENTS, expired),
    "dispatched": (FULFILMENT_EVENTS, dispatched),
    "dispatch_failed": (FULFILMENT_EVENTS, dispatch_failed),
}


def apply(harness: Harness, order: str, what: str) -> None:
    """Cancels `order` by the API, or sends it the event `what` names."""
    if what == "cancel":
        answered(cancel(harness, order), 200, "cancel")
        return
    topic, event = EVENTS[what]
    sent(harness, topic, order, event(order))


@pytest.mark.behaviour("ORDER-F15")
def test_a_duplicate_event_or_an_unknown_order_flags_nothing(harness: Harness, db: Db) -> None:
    """PaymentCaptured twice: `confirmed`, one `OrderConfirmed`, no flag; DispatchConfirmed
    twice: no flag; an order nothing has: skipped.

    Source: capture db/*.txt (E7), kafka/consumer-groups.txt.
    """
    order = order_id(harness)
    sent(harness, PAYMENT_EVENTS, order, captured(order))
    sent(harness, PAYMENT_EVENTS, order, captured(order))
    assert status_of(harness, order) == "confirmed"
    assert event_types(db, order) == ["OrderConfirmed"]
    assert flags(harness, order) == []
    shipped = order_id(harness)
    sent(harness, FULFILMENT_EVENTS, shipped, dispatched(shipped))
    sent(harness, FULFILMENT_EVENTS, shipped, dispatched(shipped))
    assert flags(harness, shipped) == []
    sent(harness, PAYMENT_EVENTS, MISSING, captured(MISSING))
    sent(harness, FULFILMENT_EVENTS, MISSING, dispatch_failed(MISSING))
    assert flags(harness, MISSING) == []
    assert releases(harness, MISSING) == 0


@pytest.mark.behaviour("ORDER-F16")
def test_a_record_it_cant_act_on_is_skipped_not_dead_lettered(harness: Harness) -> None:
    """Null, undecodable, a payload missing a field, an orderId not a UUID, DispatchConfirmed
    without items, another eventType: committed past, nothing on `<topic>-dlq`, and the
    next record is handled.

    Source: capture kafka/*-dlq.txt (only the Postgres-down records), consumer-groups.txt.
    """
    order = order_id(harness)
    before = {t: len(dead_letters(harness, t)) for t in (PAYMENT_EVENTS, FULFILMENT_EVENTS)}
    for topic, value in (
        (PAYMENT_EVENTS, None),
        (PAYMENT_EVENTS, "{not json"),
        (PAYMENT_EVENTS, envelope("PaymentCaptured", {"orderId": order})),
        (PAYMENT_EVENTS, captured("not-a-uuid")),
        (PAYMENT_EVENTS, envelope("PaymentAuthorized", {"orderId": order})),
        (FULFILMENT_EVENTS, None),
        (FULFILMENT_EVENTS, "{not json"),
        (FULFILMENT_EVENTS, envelope("DispatchConfirmed", {"orderId": order, "trackingNo": "T"})),
        (FULFILMENT_EVENTS, envelope("DispatchFailed", {"orderId": order})),
        (FULFILMENT_EVENTS, envelope("PickStarted", {"orderId": order})),
    ):
        sent(harness, topic, f"k-{order}", value)
    assert status_of(harness, order) == "authorized"
    after = {t: len(dead_letters(harness, t)) for t in (PAYMENT_EVENTS, FULFILMENT_EVENTS)}
    assert after == before
    sent(harness, PAYMENT_EVENTS, order, captured(order))
    assert status_of(harness, order) == "confirmed"


@pytest.mark.behaviour("ORDER-F16")
def test_a_record_it_cant_store_is_dead_lettered_with_its_key_and_value(
    harness: Harness,
) -> None:
    """Postgres down: the record goes to `<topic>-dlq` once, its key and value as sent, and
    the group moves past it.

    Source: capture kafka/payment-events-dlq.txt, fulfilment-events-dlq.txt.
    """
    order = order_id(harness)
    records = {PAYMENT_EVENTS: captured(order), FULFILMENT_EVENTS: dispatched(order)}
    before = {t: len(dead_letters(harness, t)) for t in records}
    harness.postgres.stop()
    try:
        for topic, value in records.items():
            sent(harness, topic, order, value)
    finally:
        harness.postgres.start()
    for topic, value in records.items():
        new = dead_letters(harness, topic)[before[topic] :]
        assert [(r.key, r.value) for r in new] == [(order, value)], topic


@pytest.mark.behaviour("ORDER-F17")
def test_an_operator_resolves_a_flag_and_the_first_resolver_wins(harness: Harness) -> None:
    """For a `Bearer` operator token: 200 with the flag resolved, the operator, the trimmed
    note and resolvedAt; again 200 with the first resolution; no or a wrong token 401;
    another status 400; no flag 404 "Reconciliation flag not found".

    Source: capture http/resolve-*.txt, recon-200-resolved.txt.
    """
    order = order_id(harness)
    sent(harness, PAYMENT_EVENTS, order, capture_failed(order))
    path = f"/reconciliations/{order}"

    def resolve(body: bytes, authorization: str | None = f"Bearer {TOKEN}") -> HttpResponse:
        headers = dict(JSON)
        if authorization is not None:
            headers["Authorization"] = authorization
        return call(harness, "PATCH", path, body=body, headers=headers)

    resolved_body = b'{"status":"resolved","note":" Refunded manually "}'
    for authorization in (None, "Bearer wrong"):
        refused = answered(resolve(resolved_body, authorization), 401, f"{authorization}")
        assert refused.json() == {"error": "Invalid operator token"}
    answered(resolve(b'{"status":"open"}'), 400, "status open")
    missing = call(
        harness,
        "PATCH",
        f"/reconciliations/{MISSING}",
        body=b'{"status":"resolved"}',
        headers=JSON | {"Authorization": f"Bearer {TOKEN}"},
    )
    assert answered(missing, 404, "no flag").json() == {"error": "Reconciliation flag not found"}
    first = answered(resolve(resolved_body), 200, "resolve").json()
    assert set(first) == {
        "orderId",
        "reason",
        "status",
        "createdAt",
        "operatorId",
        "note",
        "resolvedAt",
    }
    assert (first["orderId"], first["status"], first["operatorId"], first["note"]) == (
        order,
        "resolved",
        OPERATOR,
        "Refunded manually",
    )
    assert first["resolvedAt"] is not None
    again = answered(resolve(b'{"status":"resolved","note":"second"}'), 200, "again").json()
    assert again == first
    (listed,) = flags(harness, order)
    assert listed == first

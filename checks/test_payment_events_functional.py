# SPDX-License-Identifier: MIT

"""payment-service's consumers, functional (gluon all-Rust Stage A, payment):
DispatchConfirmed on `fulfilment-events` captures an authorized payment (`PaymentCaptured`)
or, declined, fails it (`PaymentFailed`); DispatchFailed and OrderCancelled on
`order-events` void it; a late event after another outcome flags the order for manual
reconciliation, and an operator resolves the flag.

Each check authorizes through the API, sends its records, and waits until the consumer
group has committed past them (`payment_support.sent`): the Scala consumers commit only
after handling, so from then on a record's outcome (a status, an outbox row, a flag, a
dead letter, nothing) is there to look at.

Expectations come from the reference: the capture `contracts/payment-service/20261123`
(`db/payments-after-events.txt`, `db/outbox-after-events.txt`, `db/reconciliation.txt`,
`kafka/*-dlq.txt`, `http/recon-*.txt`, `http/resolve-*.txt`, `http/expire-409-captured.txt`)
and the Scala `FulfilmentEventConsumer`/`OrderCancelledConsumer`/`PaymentRace`/
`ReconciliationRoutes`/`OperatorAuth`.
"""

import json

import pytest
from payment_support import (
    CAPTURE_DECLINE,
    FULFILMENT_EVENTS,
    MISSING,
    ORDER_EVENTS,
    TOKEN,
    Db,
    authorized,
    cancelled,
    captured_json,
    dead_letters,
    declined,
    dispatch_failed,
    dispatched,
    envelope,
    event_types,
    expire,
    flags,
    new_order,
    outbox,
    payment_row,
    reasons,
    sent,
    status_of,
)
from support import JSON, answered, call

from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse

pytestmark = pytest.mark.service("payment-service")
"""payment-service's contract: deselected in a run for another service (RPN-3)."""


def resolve(harness: Harness, order: str, body: object, authorization: str | None) -> HttpResponse:
    """`PATCH /reconciliations/{order}`, as it answers."""
    headers = JSON | ({} if authorization is None else {"Authorization": authorization})
    data = json.dumps(body).encode()
    return call(harness, "PATCH", f"/reconciliations/{order}", body=data, headers=headers)


def flagged(harness: Harness) -> str:
    """A fresh order flagged `void_after_capture` (captured, then cancelled); its id."""
    order = authorized(harness)
    sent(harness, FULFILMENT_EVENTS, order, dispatched(order))
    sent(harness, ORDER_EVENTS, order, cancelled(order))
    return order


@pytest.mark.behaviour("PAY-F10")
def test_dispatch_confirmed_captures_and_writes_payment_captured(harness: Harness, db: Db) -> None:
    """The payment is `captured`; `PaymentCaptured` {orderId, amountCents, timestamp}
    follows `PaymentAuthorized` in the outbox; a duplicate changes nothing; the operator
    can no longer expire it (409 "Payment is captured, not authorized").

    Source: capture db/payments-after-events.txt, db/outbox-after-events.txt (orders …10,
    …17), http/expire-409-captured.txt.
    """
    order = authorized(harness, amount=1234)
    sent(harness, FULFILMENT_EVENTS, order, dispatched(order))
    assert status_of(db, order) == "captured"
    assert event_types(db, order) == ["PaymentAuthorized", "PaymentCaptured"]
    captured = outbox(db, order)[1]
    assert captured["aggregate_id"] == captured["correlation_id"] == order
    payload = captured["envelope"]["payload"]
    assert set(payload) == {"orderId", "amountCents", "timestamp"}
    assert (payload["orderId"], payload["amountCents"]) == (order, 1234)
    sent(harness, FULFILMENT_EVENTS, order, dispatched(order))
    assert event_types(db, order) == ["PaymentAuthorized", "PaymentCaptured"]
    assert reasons(harness, order) == []
    refused = expire(harness, order, f"Bearer {TOKEN}")
    answered(refused, 409, "expire a captured payment")
    assert refused.json() == {"error": "Payment is captured, not authorized"}


@pytest.mark.behaviour("PAY-F11")
def test_a_declined_capture_fails_the_payment_and_writes_payment_failed(
    harness: Harness, db: Db
) -> None:
    """The payment is `failed` with `capture_failed`; `PaymentFailed` {orderId, paymentId,
    amountCents, reason capture_failed, timestamp} in the outbox.

    Source: capture db/payments-after-events.txt, db/outbox-after-events.txt (order …11).
    """
    order = authorized(harness, card=CAPTURE_DECLINE)
    sent(harness, FULFILMENT_EVENTS, order, dispatched(order))
    row = payment_row(db, order)
    assert row is not None
    assert (row["status"], row["decline_reason"]) == ("failed", "capture_failed")
    assert event_types(db, order) == ["PaymentAuthorized", "PaymentFailed"]
    payload = outbox(db, order)[1]["envelope"]["payload"]
    assert set(payload) == {"orderId", "paymentId", "amountCents", "reason", "timestamp"}
    assert (
        payload["orderId"],
        payload["paymentId"],
        payload["amountCents"],
        payload["reason"],
    ) == (
        order,
        row["id"],
        4999,
        "capture_failed",
    )


@pytest.mark.behaviour("PAY-F12")
@pytest.mark.parametrize(
    ("topic", "event"),
    [(FULFILMENT_EVENTS, dispatch_failed), (ORDER_EVENTS, cancelled)],
    ids=["DispatchFailed", "OrderCancelled"],
)
def test_a_failed_dispatch_or_a_cancellation_voids_the_hold(
    harness: Harness, db: Db, topic: str, event: object
) -> None:
    """The payment is `voided`; nothing more in the outbox, no flag; a duplicate changes
    nothing.

    Source: capture db/payments-after-events.txt (orders …12, …13), db/reconciliation.txt.
    """
    assert callable(event)
    order = authorized(harness)
    sent(harness, topic, order, event(order))
    assert status_of(db, order) == "voided"
    sent(harness, topic, order, event(order))
    assert status_of(db, order) == "voided"
    assert event_types(db, order) == ["PaymentAuthorized"]
    assert reasons(harness, order) == []


@pytest.mark.behaviour("PAY-F13")
def test_a_late_event_after_another_outcome_flags_the_order(harness: Harness, db: Db) -> None:
    """Voided, then DispatchConfirmed: `capture_after_void`. Captured, then OrderCancelled
    or DispatchFailed: `void_after_capture`. Declined at authorize, then DispatchConfirmed:
    `capture_after_failed`. The status stands, nothing more in the outbox, one flag per
    order; an order with no payment is skipped.

    Source: capture db/reconciliation.txt (orders …14, …15, …16, …19), db/*.txt.
    """
    voided = authorized(harness)
    sent(harness, ORDER_EVENTS, voided, cancelled(voided))
    sent(harness, FULFILMENT_EVENTS, voided, dispatched(voided))
    assert (status_of(db, voided), reasons(harness, voided)) == ("voided", ["capture_after_void"])
    for late_topic, late in ((ORDER_EVENTS, cancelled), (FULFILMENT_EVENTS, dispatch_failed)):
        captured = authorized(harness)
        sent(harness, FULFILMENT_EVENTS, captured, dispatched(captured))
        sent(harness, late_topic, captured, late(captured))
        assert (status_of(db, captured), reasons(harness, captured)) == (
            "captured",
            ["void_after_capture"],
        )
        assert event_types(db, captured) == ["PaymentAuthorized", "PaymentCaptured"]
    failed = declined(harness)
    sent(harness, FULFILMENT_EVENTS, failed, dispatched(failed))
    sent(harness, FULFILMENT_EVENTS, failed, dispatched(failed))
    assert (status_of(db, failed), reasons(harness, failed)) == ("failed", ["capture_after_failed"])
    assert outbox(db, failed) == []
    unknown = new_order()
    sent(harness, FULFILMENT_EVENTS, unknown, dispatched(unknown))
    assert (status_of(db, unknown), reasons(harness, unknown)) == (None, [])


@pytest.mark.behaviour("PAY-F14")
def test_records_it_cant_act_on_are_dead_lettered(harness: Harness) -> None:
    """Undecodable, a payload missing a field, a DispatchConfirmed without its items, or
    another eventType on `fulfilment-events` go to `<topic>-dlq` once with their key and
    value; another eventType on `order-events` is skipped. The consumers move on.

    Source: capture kafka/order-events-dlq.txt, kafka/fulfilment-events-dlq.txt,
    kafka/consumer-groups.txt; Scala FulfilmentEventConsumer ("Unknown fulfilment-events
    event type"), OrderCancelledConsumer ("Ignoring unrelated order-events event type").
    """
    authorized(harness)
    poison = {
        ORDER_EVENTS: [
            ("k-bad", "{not json"),
            ("k-bad-payload", envelope("OrderCancelled", {"customerId": "c"})),
        ],
        FULFILMENT_EVENTS: [
            ("k-bad", "{not json"),
            ("k-bad-payload", envelope("DispatchFailed", {"orderId": "x"})),
            ("k-no-items", envelope("DispatchConfirmed", {"orderId": "x", "trackingNo": "T"})),
            ("k-unrelated", envelope("PickStarted", {"orderId": "x"})),
        ],
    }
    for topic, records in poison.items():
        before = len(dead_letters(harness, topic))
        for key, value in records:
            sent(harness, topic, key, value)
        letters = dead_letters(harness, topic)[before:]
        assert [(r.key, r.value) for r in letters] == records, topic
    before = len(dead_letters(harness, ORDER_EVENTS))
    sent(harness, ORDER_EVENTS, "k-unrelated", envelope("OrderPlaced", {"orderId": "x"}))
    assert len(dead_letters(harness, ORDER_EVENTS)) == before
    order = authorized(harness)
    sent(harness, ORDER_EVENTS, order, cancelled(order))
    assert reasons(harness, order) == []


@pytest.mark.behaviour("PAY-F15")
def test_reconciliations_are_listed_newest_first_and_filtered(harness: Harness) -> None:
    """Each flag: orderId, reason, status open, createdAt, and null operatorId, note,
    resolvedAt. `?status` (open, resolved; another 400 "Invalid reconciliation status:
    only 'resolved' is accepted") and `?orderId` (any text; none `[]`) filter.

    Source: capture http/recon-*.txt; Scala ReconciliationRoutes.
    """
    first = flagged(harness)
    second = flagged(harness)
    [flag] = flags(harness, second)
    assert set(flag) == {
        "orderId",
        "reason",
        "status",
        "createdAt",
        "operatorId",
        "note",
        "resolvedAt",
    }
    assert (flag["orderId"], flag["reason"], flag["status"]) == (
        second,
        "void_after_capture",
        "open",
    )
    assert (flag["operatorId"], flag["note"], flag["resolvedAt"]) == (None, None, None)
    listed = answered(call(harness, "GET", "/reconciliations?status=open"), 200, "GET open").json()
    orders = [f["orderId"] for f in listed]
    assert orders.index(second) < orders.index(first), "newest first"
    assert set(captured_json("recon-200")[0]) == set(flag)
    none = answered(call(harness, "GET", "/reconciliations?orderId=nope"), 200, "GET unknown")
    assert none.json() == []
    refused = call(harness, "GET", "/reconciliations?status=closed")
    answered(refused, 400, "GET ?status=closed")
    assert refused.json() == {"error": "Invalid reconciliation status: only 'resolved' is accepted"}


@pytest.mark.behaviour("PAY-F16")
def test_an_operator_resolves_a_flag_and_the_first_resolver_wins(harness: Harness) -> None:
    """A `Bearer` operator token (scheme any case, token trimmed) resolves the flag: 200
    with status resolved, operatorId dev-operator, the note and resolvedAt; a repeat is
    200 unchanged. No token or a wrong one 401 "Invalid operator token"; a status other
    than `resolved` 400; no flag 404 "Reconciliation flag not found".

    Source: capture http/resolve-*.txt, recon-200-resolved.txt; Scala OperatorAuth.
    """
    order = flagged(harness)
    for authorization in (None, "Bearer wrong"):
        refused = resolve(harness, order, {"status": "resolved"}, authorization)
        answered(refused, 401, f"resolve with {authorization}")
        assert refused.json() == {"error": "Invalid operator token"}
    bearer = f"Bearer {TOKEN}"
    wrong = resolve(harness, order, {"status": "open"}, bearer)
    answered(wrong, 400, "resolve to open")
    assert wrong.json() == {"error": "Invalid reconciliation status: only 'resolved' is accepted"}
    missing = resolve(harness, MISSING, {"status": "resolved"}, bearer)
    answered(missing, 404, "resolve, no flag")
    assert missing.json() == {"error": "Reconciliation flag not found"}
    done = resolve(harness, order, {"status": "resolved", "note": "Refunded manually"}, bearer)
    resolved = answered(done, 200, "resolve").json()
    assert (resolved["status"], resolved["operatorId"], resolved["note"]) == (
        "resolved",
        "dev-operator",
        "Refunded manually",
    )
    assert resolved["resolvedAt"] is not None
    again = resolve(harness, order, {"status": "resolved", "note": "second"}, f"bearer  {TOKEN} ")
    assert answered(again, 200, "resolve again").json() == resolved
    listed = answered(call(harness, "GET", "/reconciliations?status=resolved"), 200, "GET resolved")
    assert order in [f["orderId"] for f in listed.json()]

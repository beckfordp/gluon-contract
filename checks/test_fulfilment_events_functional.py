# SPDX-License-Identifier: MIT

"""fulfilment-service, its consumers, functional (gluon all-Rust Stage A, fulfilment):
what `payment-events` and `order-events` do to a task — PaymentAuthorized creating it
from order-service's snapshot, OrderCancelled aborting it or flagging one already
dispatched — what each skips, what each dead-letters, and an operator resolving a flag.

Expectations come from the reference: the capture `contracts/fulfilment-service/20261123`
(`db/*.txt`, `kafka/*.txt`, `stubs/order-service.txt`, `http/recon-*.txt`,
`resolve-*.txt`) and the Scala `PaymentAuthorizedConsumer`, `OrderCancelledConsumer`,
`OrderClient`. Each check starts by listing the tasks, a route the skeleton doesn't serve,
so a skeleton is red for its 404.
"""

from datetime import datetime

import pytest
from fulfilment_support import (
    ADDRESS,
    ITEMS,
    MISSING,
    OPERATOR,
    ORDER_EVENTS,
    PAYMENT_EVENTS,
    TOKEN,
    Db,
    authorized,
    cancelled,
    dead_letters,
    envelope,
    flags,
    lookups,
    moved,
    new_order,
    new_task,
    outbox,
    packed,
    recovered,
    sent,
    state_of,
    stub,
    task_of,
    tasks,
    unaddressed_order,
    unknown_order,
)
from support import JSON, answered, call

from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse

pytestmark = pytest.mark.service("fulfilment-service")
"""fulfilment-service's contract: deselected in a run for another service (RPN-3)."""


@pytest.mark.behaviour("FUL-F1")
def test_payment_authorized_creates_a_pending_task_from_the_orders_snapshot(
    harness: Harness, db: Db
) -> None:
    """It asks order-service for `GET /orders/{orderId}` and creates a PENDING task with
    the lines {sku, productName, quantity, unitPriceCents} and the shipping address;
    createdAt = updatedAt, no tracking, carrier or failure, nothing in the outbox; a second
    PaymentAuthorized for the order changes nothing.

    Source: capture db/tasks-after-authorized.txt, stubs/order-service.txt,
    http/list-200-pending.txt; Scala PaymentAuthorizedConsumer, OrderClient.
    """
    tasks(harness)
    order = new_order()
    sent(harness, PAYMENT_EVENTS, order, authorized(order))
    assert [(r.method, r.path) for r in lookups(harness, order)] == [("GET", f"/orders/{order}")]
    task = task_of(harness, order)
    assert task is not None
    assert set(task) == {
        "orderId",
        "state",
        "items",
        "shippingAddress",
        "trackingNo",
        "carrier",
        "failureReason",
        "createdAt",
        "updatedAt",
    }
    assert (task["state"], task["items"], task["shippingAddress"]) == ("PENDING", ITEMS, ADDRESS)
    assert (task["trackingNo"], task["carrier"], task["failureReason"]) == (None, None, None)
    assert datetime.fromisoformat(task["createdAt"]) == datetime.fromisoformat(task["updatedAt"])
    assert outbox(db, order) == []
    sent(harness, PAYMENT_EVENTS, order, authorized(order))
    assert task_of(harness, order) == task
    assert [t["orderId"] for t in tasks(harness)].count(order) == 1


@pytest.mark.behaviour("FUL-F2")
def test_an_order_order_service_doesnt_know_or_cant_ship_is_skipped(harness: Harness) -> None:
    """order-service answering 404, or the order without a shipping address: no task, and
    the consumer moves on.

    Source: capture db/tasks-after-authorized.txt (no task for f2f2f2f2-… or 3f2b8c1e-…).
    """
    tasks(harness)
    before = len(dead_letters(harness, PAYMENT_EVENTS))
    for order in (unknown_order(), unaddressed_order()):
        sent(harness, PAYMENT_EVENTS, order, authorized(order))
        assert len(lookups(harness, order)) == 1, order
        assert task_of(harness, order) is None, order
    assert len(dead_letters(harness, PAYMENT_EVENTS)) == before
    assert state_of(harness, new_task(harness)) == "PENDING"


@pytest.mark.behaviour("FUL-F3")
def test_order_service_failing_dead_letters_the_record_with_its_key_and_value(
    harness: Harness,
) -> None:
    """order-service answering 503: retried, then `payment-events-dlq` gets the record once
    with its key and value; no task.

    Source: capture kafka/payment-events-dlq.txt, db/task-after-order-unavailable.txt,
    stubs/order-service.txt.
    """
    tasks(harness)
    order = new_order()
    before = len(dead_letters(harness, PAYMENT_EVENTS))
    value = authorized(order)

    def down(path: str) -> tuple[int, bytes] | None:
        return (503, b"") if order in path else None

    try:
        with stub(harness).answering_gets(down):
            sent(harness, PAYMENT_EVENTS, order, value)
        assert len(lookups(harness, order)) > 1, "not retried"
        new = dead_letters(harness, PAYMENT_EVENTS)[before:]
        assert [(r.key, r.value) for r in new] == [(order, value)]
        assert task_of(harness, order) is None
    finally:
        recovered(harness)


@pytest.mark.behaviour("FUL-F4")
def test_a_payment_events_record_it_cant_act_on_is_skipped_not_dead_lettered(
    harness: Harness,
) -> None:
    """Not JSON, a payload missing a field, an orderId not a UUID, another eventType: each
    skipped without a lookup, nothing dead-lettered, and the consumer moves on.

    Source: capture kafka/payment-events-dlq.txt (only the order-service failure),
    db/tasks-after-authorized.txt; Scala PaymentAuthorizedConsumer.run.
    """
    tasks(harness)
    order = new_order()
    before = len(dead_letters(harness, PAYMENT_EVENTS))
    for value in (
        "not json",
        envelope("PaymentAuthorized", {"orderId": order}),
        authorized("not-a-uuid"),
        envelope("PaymentCaptured", {"orderId": order, "amountCents": 1, "timestamp": "x"}),
    ):
        sent(harness, PAYMENT_EVENTS, f"k-{order}", value)
    assert lookups(harness, order) == []
    assert len(dead_letters(harness, PAYMENT_EVENTS)) == before
    sent(harness, PAYMENT_EVENTS, order, authorized(order))
    assert state_of(harness, order) == "PENDING"


@pytest.mark.behaviour("FUL-F10")
def test_order_cancelled_aborts_a_task_that_hasnt_dispatched(harness: Harness, db: Db) -> None:
    """PENDING, PICKING or PACKED → CANCELLED (with or without a reason), writing nothing;
    again, or for a task nothing has, nothing changes and nothing is flagged.

    Source: capture db/tasks-after-events.txt (…06, …07, …08), db/reconciliation.txt;
    Scala OrderCancelledConsumer.
    """
    pending = new_task(harness)
    picking = new_task(harness)
    moved(harness, picking, "start-picking")
    packed_order = packed(harness)
    for order, reason in ((pending, "customer"), (picking, None), (packed_order, "operator")):
        sent(harness, ORDER_EVENTS, order, cancelled(order, reason))
        assert state_of(harness, order) == "CANCELLED", order
        assert outbox(db, order) == []
    sent(harness, ORDER_EVENTS, pending, cancelled(pending))
    sent(harness, ORDER_EVENTS, MISSING, cancelled(MISSING))
    assert state_of(harness, pending) == "CANCELLED"
    assert flags(harness, pending) == []
    cancelled_ones = {t["orderId"] for t in tasks(harness, "CANCELLED")}
    assert {pending, picking, packed_order} <= cancelled_ones


@pytest.mark.behaviour("FUL-F10")
def test_order_cancelled_after_dispatch_flags_the_task_once(harness: Harness) -> None:
    """A DISPATCHED task stays DISPATCHED and is flagged "cancel_after_dispatch" once (a
    second OrderCancelled adds nothing); a DISPATCH_FAILED one is skipped, not flagged.

    Source: capture db/tasks-after-events.txt (…01, …02), db/reconciliation.txt.
    """
    shipped = packed(harness)
    moved(harness, shipped, "dispatch", {"trackingNo": "GLN-1", "carrier": "DHL"})
    failed = new_task(harness)
    moved(harness, failed, "fail", {"reason": "damaged"})
    for _ in range(2):
        sent(harness, ORDER_EVENTS, shipped, cancelled(shipped))
    sent(harness, ORDER_EVENTS, failed, cancelled(failed))
    assert (state_of(harness, shipped), state_of(harness, failed)) == (
        "DISPATCHED",
        "DISPATCH_FAILED",
    )
    (flag,) = flags(harness, shipped)
    assert (flag["orderId"], flag["reason"], flag["status"]) == (
        shipped,
        "cancel_after_dispatch",
        "open",
    )
    assert (flag["operatorId"], flag["note"], flag["resolvedAt"]) == (None, None, None)
    assert flags(harness, failed) == []


@pytest.mark.behaviour("FUL-F11")
def test_an_order_events_record_it_cant_act_on_is_dead_lettered_another_type_skipped(
    harness: Harness,
) -> None:
    """Not JSON, an OrderCancelled payload missing a field, an orderId not a UUID: each to
    `order-events-dlq` once with its key and value; another eventType skipped; the consumer
    moves on.

    Source: capture kafka/order-events-dlq.txt (o1 to o3; o4, OrderConfirmed, absent).
    """
    order = new_task(harness)
    before = len(dead_letters(harness, ORDER_EVENTS))
    poison = [
        (f"p1-{order}", "not json"),
        (f"p2-{order}", envelope("OrderCancelled", {"orderId": order})),
        (f"p3-{order}", cancelled("not-a-uuid")),
    ]
    for key, value in poison:
        sent(harness, ORDER_EVENTS, key, value)
    other = envelope("OrderConfirmed", {"orderId": order, "customerId": "c", "timestamp": "x"})
    sent(harness, ORDER_EVENTS, order, other)
    new = dead_letters(harness, ORDER_EVENTS)[before:]
    assert [(r.key, r.value) for r in new] == poison
    assert state_of(harness, order) == "PENDING"
    sent(harness, ORDER_EVENTS, order, cancelled(order))
    assert state_of(harness, order) == "CANCELLED"


@pytest.mark.behaviour("FUL-F13")
def test_an_operator_resolves_a_flag_and_the_first_resolver_wins(harness: Harness) -> None:
    """For a `Bearer` operator token (scheme any case, token trimmed): 200 with the flag
    resolved, the operator, the trimmed note and resolvedAt; again 200 with the first
    resolution; no or a wrong token 401; another status 400; no flag 404 "Reconciliation
    flag not found".

    Source: capture http/resolve-*.txt, recon-200-resolved.txt.
    """
    order = packed(harness)
    moved(harness, order, "dispatch", {"trackingNo": "GLN-1", "carrier": "DHL"})
    sent(harness, ORDER_EVENTS, order, cancelled(order))
    path = f"/reconciliations/{order}"

    def resolve(body: bytes, authorization: str | None = f"Bearer {TOKEN}") -> HttpResponse:
        headers = dict(JSON)
        if authorization is not None:
            headers["Authorization"] = authorization
        return call(harness, "PATCH", path, body=body, headers=headers)

    resolved_body = b'{"status":"resolved","note":" Re-shipped "}'
    for authorization in (None, "Bearer wrong"):
        refused = answered(resolve(resolved_body, authorization), 401, f"{authorization}")
        assert refused.json() == {"error": "Invalid operator token"}
    open_status = answered(resolve(b'{"status":"open"}'), 400, "status open")
    assert open_status.json() == {
        "error": "Invalid reconciliation status: only 'resolved' is accepted"
    }
    missing = call(
        harness,
        "PATCH",
        f"/reconciliations/{MISSING}",
        body=b'{"status":"resolved"}',
        headers=JSON | {"Authorization": f"Bearer {TOKEN}"},
    )
    assert answered(missing, 404, "no flag").json() == {"error": "Reconciliation flag not found"}
    first = answered(resolve(resolved_body, f"bearer  {TOKEN} "), 200, "resolve").json()
    assert (first["orderId"], first["status"], first["operatorId"], first["note"]) == (
        order,
        "resolved",
        OPERATOR,
        "Re-shipped",
    )
    assert first["resolvedAt"] is not None
    again = answered(resolve(b'{"status":"resolved","note":"second"}'), 200, "again").json()
    assert again == first
    (listed,) = flags(harness, order)
    assert listed == first
    resolved = call(harness, "GET", f"/reconciliations?status=resolved&orderId={order}")
    assert answered(resolved, 200, "resolved").json() == [first]
    open_now = call(harness, "GET", f"/reconciliations?status=open&orderId={order}")
    assert answered(open_now, 200, "open").json() == []

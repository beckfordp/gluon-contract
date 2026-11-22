# SPDX-License-Identifier: MIT

"""inventory-service's consumers, functional (gluon all-Rust Stage A, inventory):
OrderCancelled on `order-events` releases an order's stock, DispatchConfirmed on
`fulfilment-events` ships it, a race between them flags the order for manual
reconciliation, and an operator resolves the flag.

Each check reserves through the API, sends its records, and waits until the consumer
group has committed past them (`inventory_support.sent`): the Scala consumers commit
only after handling, so from then on a record's outcome (stock moved, a flag, a dead
letter, nothing) is there to look at.

Expectations come from the reference: the capture `contracts/inventory-service/20261122`
(`db/ledger.txt`, `db/reconciliation.txt`, `kafka/*-dlq.txt`, `http/recon-*.txt`,
`http/resolve-*.txt`) and the Scala `OrderCancelledConsumer`/`FulfilmentEventConsumer`/
`ReconciliationRoutes`/`OperatorAuth`.
"""

import json
import uuid

import pytest
from inventory_support import (
    FULFILMENT_EVENTS,
    MISSING,
    ORDER_EVENTS,
    TOKEN,
    cancelled,
    captured_json,
    dead_letters,
    dispatched,
    envelope,
    flags,
    ledger,
    line,
    new_stock,
    release,
    reserved,
    sent,
    stock_of,
)
from support import JSON, answered, call

from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse

pytestmark = pytest.mark.service("inventory-service")
"""inventory-service's contract: deselected in a run for another service (RPN-3)."""


def statuses(harness: Harness, order: str) -> list[str]:
    """The order's ledger statuses, in line order."""
    return [row["status"] for row in ledger(harness, order)]


def resolve(harness: Harness, order: str, body: object, authorization: str | None) -> HttpResponse:
    """`PATCH /reconciliations/{order}`, as it answers."""
    headers = JSON | ({} if authorization is None else {"Authorization": authorization})
    data = json.dumps(body).encode()
    return call(harness, "PATCH", f"/reconciliations/{order}", body=data, headers=headers)


def flagged(harness: Harness) -> tuple[str, str]:
    """A fresh order flagged `cancel_after_dispatch`: (order, sku)."""
    sku = new_stock(harness, 5)["sku"]
    order = reserved(harness, line(sku, 1))
    sent(harness, FULFILMENT_EVENTS, order, dispatched(order))
    sent(harness, ORDER_EVENTS, order, cancelled(order))
    return order, sku


@pytest.mark.behaviour("INV-F12")
def test_order_cancelled_releases_the_orders_stock(harness: Harness) -> None:
    """The order's active lines go back to available and are released; no flag.

    Source: capture db/ledger.txt (order …05 released), http/stock-after-events.txt.
    """
    sku = new_stock(harness, 10)["sku"]
    order = reserved(harness, line(sku, 3))
    sent(harness, ORDER_EVENTS, order, cancelled(order))
    assert stock_of(harness, sku) == (10, 0)
    assert statuses(harness, order) == ["released"]
    assert flags(harness, order) == []


@pytest.mark.behaviour("INV-F12")
def test_order_cancelled_after_dispatch_flags_the_order(harness: Harness) -> None:
    """Cancelled once shipped: nothing to release, stock unchanged, an open
    `cancel_after_dispatch` flag.

    Source: capture db/ledger.txt and db/reconciliation.txt (order …06).
    """
    order, sku = flagged(harness)
    assert stock_of(harness, sku) == (4, 0)
    assert statuses(harness, order) == ["shipped"]
    [flag] = flags(harness, order)
    assert (flag["reason"], flag["status"]) == ("cancel_after_dispatch", "open")
    assert (flag["operatorId"], flag["note"], flag["resolvedAt"]) == (None, None, None)


@pytest.mark.behaviour("INV-F13")
def test_dispatch_confirmed_ships_the_orders_stock(harness: Harness) -> None:
    """Active lines become shipped: reserved goes down, available stays; a duplicate
    changes nothing; no flag.

    Source: capture db/ledger.txt (orders …06, …08), http/stock-after-events.txt.
    """
    sku = new_stock(harness, 10)["sku"]
    order = reserved(harness, line(sku, 2), line(sku, 1))
    sent(harness, FULFILMENT_EVENTS, order, dispatched(order))
    assert stock_of(harness, sku) == (7, 0)
    assert statuses(harness, order) == ["shipped", "shipped"]
    sent(harness, FULFILMENT_EVENTS, order, dispatched(order))
    assert stock_of(harness, sku) == (7, 0)
    assert flags(harness, order) == []


@pytest.mark.behaviour("INV-F13")
def test_dispatch_confirmed_after_release_flags_the_order(harness: Harness) -> None:
    """Dispatched once released: stock unchanged, an open `dispatch_after_release` flag.
    An order never reserved is skipped: no flag.

    Source: capture db/reconciliation.txt (orders …07; …09 never reserved).
    """
    sku = new_stock(harness, 10)["sku"]
    order = reserved(harness, line(sku, 2))
    release(harness, order)
    sent(harness, FULFILMENT_EVENTS, order, dispatched(order))
    assert stock_of(harness, sku) == (10, 0)
    assert statuses(harness, order) == ["released"]
    [flag] = flags(harness, order)
    assert (flag["reason"], flag["status"]) == ("dispatch_after_release", "open")
    unknown = str(uuid.uuid4())
    sent(harness, FULFILMENT_EVENTS, unknown, dispatched(unknown))
    assert flags(harness, unknown) == []


@pytest.mark.parametrize("topic", [ORDER_EVENTS, FULFILMENT_EVENTS])
@pytest.mark.behaviour("INV-F14")
def test_a_bad_record_is_dead_lettered_as_it_came_and_the_consumer_moves_on(
    harness: Harness, topic: str
) -> None:
    """Undecodable JSON, an envelope whose payload lacks orderId, and a non-UUID orderId
    each go to `<topic>-dlq` once with their key and value; an unrelated eventType is
    skipped, not dead-lettered; the next good record is handled.

    Source: capture kafka/order-events-dlq.txt, fulfilment-events-dlq.txt (k-bad,
    k-bad-payload, k-bad-id; no k-unrelated).
    """
    sku = new_stock(harness, 5)["sku"]
    order = reserved(harness, line(sku, 1))
    tag = uuid.uuid4().hex[:8]
    event_type = "OrderCancelled" if topic == ORDER_EVENTS else "DispatchConfirmed"
    bad = {
        f"bad-{tag}": "{not json",
        f"bad-payload-{tag}": envelope(event_type, {"customerId": "c"}),
        f"bad-id-{tag}": envelope(
            event_type,
            {
                "orderId": "nope",
                "customerId": "c",
                "timestamp": "2026-11-22T10:00:00Z",
                "trackingNo": "TRK-1",
            },
        ),
    }
    for key, value in bad.items():
        sent(harness, topic, key, value)
    sent(harness, topic, f"unrelated-{tag}", envelope("SomethingElse", {"orderId": order}))
    good = cancelled(order) if topic == ORDER_EVENTS else dispatched(order)
    sent(harness, topic, order, good)
    assert statuses(harness, order) == ["released" if topic == ORDER_EVENTS else "shipped"]
    letters = [(r.key, r.value) for r in dead_letters(harness, topic) if r.key and tag in r.key]
    assert sorted(letters) == sorted(bad.items())


@pytest.mark.behaviour("INV-F15")
def test_reconciliations_list_open_flags_by_status_and_order(harness: Harness) -> None:
    """A flag is listed with its fields; `?status=open` holds it, `?status=resolved`
    doesn't; `?orderId=` only it.

    Source: capture http/recon-200*.txt.
    """
    order, _ = flagged(harness)
    listed = answered(call(harness, "GET", "/reconciliations"), 200, "GET /reconciliations")
    [flag] = [f for f in listed.json() if f["orderId"] == order]
    assert set(flag) == set(captured_json("recon-200")[0])
    opened = answered(call(harness, "GET", "/reconciliations?status=open"), 200, "?status=open")
    assert order in {f["orderId"] for f in opened.json()}
    done = call(harness, "GET", "/reconciliations?status=resolved")
    assert order not in {f["orderId"] for f in answered(done, 200, "?status=resolved").json()}
    assert [f["orderId"] for f in flags(harness, order)] == [order]


@pytest.mark.behaviour("INV-F16")
def test_resolving_needs_the_operator_token(harness: Harness) -> None:
    """No token or a wrong one is 401 "Invalid operator token"; a status other than
    `resolved` 400; an order with no flag 404 "Reconciliation flag not found".

    Source: capture http/resolve-401-*.txt, resolve-400-status.txt, resolve-404.txt;
    Scala OperatorAuth.
    """
    order, _ = flagged(harness)
    body = {"status": "resolved"}
    for authorization in (None, "Bearer wrong", f"Basic {TOKEN}"):
        response = resolve(harness, order, body, authorization)
        refused = answered(response, 401, f"resolve, {authorization}")
        assert refused.json() == {"error": "Invalid operator token"}
    response = resolve(harness, order, {"status": "open"}, f"Bearer {TOKEN}")
    wanted = {"error": "Invalid reconciliation status: only 'resolved' is accepted"}
    assert answered(response, 400, "resolve, status open").json() == wanted
    response = resolve(harness, MISSING, body, f"Bearer {TOKEN}")
    missing = {"error": "Reconciliation flag not found"}
    assert answered(response, 404, "resolve, no flag").json() == missing
    [flag] = flags(harness, order)
    assert flag["status"] == "open"


@pytest.mark.behaviour("INV-F16")
def test_the_first_resolver_wins(harness: Harness) -> None:
    """200 with status resolved, the token's operator, the note and resolvedAt; a repeat
    (the scheme in any case, the token padded) is 200 with the original unchanged.

    Source: capture http/resolve-200.txt, resolve-200-again.txt.
    """
    order, _ = flagged(harness)
    first = resolve(harness, order, {"status": "resolved", "note": "Checked"}, f"Bearer {TOKEN}")
    got = answered(first, 200, "resolve").json()
    seen = (got["orderId"], got["status"], got["operatorId"], got["note"])
    assert seen == (order, "resolved", "dev-operator", "Checked")
    assert got["resolvedAt"] is not None
    again = resolve(harness, order, {"status": "resolved", "note": "x"}, f"bearer  {TOKEN} ")
    assert answered(again, 200, "resolve again").json() == got
    [flag] = flags(harness, order)
    assert flag == got

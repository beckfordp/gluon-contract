# SPDX-License-Identifier: MIT

"""Shared by payment-service's checks (gluon all-Rust Stage A, payment): payment methods
and authorizations made through the API, what the store and the outbox hold, events sent
to its consumers, and the capture's bodies."""

import json
import time
import uuid
from typing import Any

import psycopg
from support import JSON, answered, call

from gluon_contract.capture import load_exchange
from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse
from gluon_contract.kafka import KafkaBroker, Record

SERVICE = "payment-service"
MISSING = "00000000-0000-4000-8000-000000000000"
"""A well-formed id nothing has (the capture's)."""
ORIGIN = {"Origin": "http://localhost:5173"}
"""gshop's dev origin, as the capture sends it."""
TOKEN = "dev-operator-token"
"""`operator-auth.token`'s default (application.conf), which the harness leaves set."""

APPROVE = "4242 4242 4242 4242"
"""Tokenized `tok_visa_4242`: the simulated gateway's default, approve and capture."""
DECLINE = "4000000000000002"
"""`tok_visa_0002`: authorize declines `insufficient_funds` (application.conf)."""
CAPTURE_DECLINE = "5555555555554444"
"""`tok_mastercard_4444`: authorizes, then capture declines (application.conf)."""
ADDRESS = {
    "line1": "1 High Street",
    "line2": "Flat 2",
    "city": "London",
    "postalCode": "SW1A 1AA",
    "country": "GB",
}
CUSTOMER = "c1f2a3b4-5d6e-4f70-8a9b-0c1d2e3f4a5b"

ORDER_EVENTS = "order-events"
ORDER_GROUP = "payment-service-order-events"
FULFILMENT_EVENTS = "fulfilment-events"
FULFILMENT_GROUP = "payment-service-fulfilment-events"
"""The topics and groups, as the capture's kafka/consumer-groups.txt names them."""

CONSUMED_WITHIN_S = 30.0
"""How long a check waits for the group to commit past its record."""

type Db = psycopg.Connection[tuple[Any, ...]]


def method_body(card: str, *, expiry: str = "12/99", **changes: Any) -> bytes:
    """A `POST /payments/methods` body: `card` with the capture's customer and address."""
    body = {"customerId": CUSTOMER, "cardNumber": card, "expiry": expiry, "billingAddress": ADDRESS}
    return json.dumps(body | changes).encode()


def add_method(harness: Harness, card: str, **changes: Any) -> HttpResponse:
    """`POST /payments/methods`, as it answers."""
    return call(
        harness, "POST", "/payments/methods", body=method_body(card, **changes), headers=JSON
    )


def method(harness: Harness, card: str = APPROVE) -> str:
    """A fresh payment method for `card` (201); its id."""
    created: dict[str, Any] = answered(
        add_method(harness, card), 201, "POST /payments/methods"
    ).json()
    return str(created["id"])


def new_order() -> str:
    """An order id no other check uses (order-service's are UUIDs)."""
    return str(uuid.uuid4())


def authorize(harness: Harness, order: str, amount: int, method_id: str) -> HttpResponse:
    """`POST /payments/authorize`, as it answers."""
    body = json.dumps({"orderId": order, "amountCents": amount, "paymentMethodId": method_id})
    return call(harness, "POST", "/payments/authorize", body=body.encode(), headers=JSON)


def authorized(harness: Harness, card: str = APPROVE, amount: int = 4999) -> str:
    """A fresh order authorized (200) on a fresh method for `card`; its id."""
    order = new_order()
    answered(authorize(harness, order, amount, method(harness, card)), 200, "authorize")
    return order


def declined(harness: Harness) -> str:
    """A fresh order whose authorization was declined (402); its id."""
    order = new_order()
    answered(authorize(harness, order, 4999, method(harness, DECLINE)), 402, "authorize")
    return order


def expire(harness: Harness, order: str, authorization: str | None) -> HttpResponse:
    """`POST /payments/authorizations/{order}/expire`, as it answers."""
    headers = {} if authorization is None else {"Authorization": authorization}
    return call(harness, "POST", f"/payments/authorizations/{order}/expire", headers=headers)


def payment_row(db: Db, order: str) -> dict[str, Any] | None:
    """The order's `payment` row (id, status, amount, auth, decline reason), or None."""
    cursor = db.execute(
        "select id::text, status, amount_cents, auth_id, expires_at, decline_reason,"
        " payment_method_id::text from payment where order_id = %s",
        (order,),
    )
    row = cursor.fetchone()
    names = [column.name for column in cursor.description or []]
    return None if row is None else dict(zip(names, row, strict=True))


def status_of(db: Db, order: str) -> str | None:
    """The order's payment status, or None for no payment."""
    row = payment_row(db, order)
    return None if row is None else str(row["status"])


def outbox(db: Db, order: str) -> list[dict[str, Any]]:
    """The order's outbox rows in write order: aggregate_id, correlation_id, the envelope."""
    rows = db.execute(
        "select aggregate_id, correlation_id, payload::text from outbox_events"
        " where aggregate_id = %s order by created_at, id",
        (order,),
    ).fetchall()
    return [
        {"aggregate_id": key, "correlation_id": correlation, "envelope": json.loads(payload)}
        for key, correlation, payload in rows
    ]


def event_types(db: Db, order: str) -> list[str]:
    """The eventTypes of the order's outbox rows, in write order."""
    return [str(row["envelope"]["eventType"]) for row in outbox(db, order)]


def flags(harness: Harness, order: str) -> list[dict[str, Any]]:
    """The order's reconciliation flags."""
    response = call(harness, "GET", f"/reconciliations?orderId={order}")
    found: list[dict[str, Any]] = answered(response, 200, "GET /reconciliations").json()
    return found


def reasons(harness: Harness, order: str) -> list[str]:
    """The reasons of the order's reconciliation flags."""
    return [str(flag["reason"]) for flag in flags(harness, order)]


def envelope(event_type: str, payload: Any) -> str:
    """An event envelope (docs/system-design.md "Envelope"), a fresh eventId."""
    return json.dumps(
        {
            "eventId": str(uuid.uuid4()),
            "eventType": event_type,
            "timestamp": "2026-11-22T10:00:00Z",
            "source": "contract",
            "correlationId": str(uuid.uuid4()),
            "payload": payload,
        }
    )


def cancelled(order: str) -> str:
    """An OrderCancelled envelope for `order` (the capture's payload)."""
    payload = {
        "orderId": order,
        "customerId": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
        "timestamp": "2026-11-22T10:00:00Z",
        "reason": "customer",
    }
    return envelope("OrderCancelled", payload)


ITEMS = [{"sku": "SKU-A", "productName": "Cup", "quantity": 1, "unitPriceCents": 4999}]


def dispatched(order: str) -> str:
    """A DispatchConfirmed envelope for `order`, with its item snapshot."""
    return envelope("DispatchConfirmed", {"orderId": order, "trackingNo": "TRK-1", "items": ITEMS})


def dispatch_failed(order: str) -> str:
    """A DispatchFailed envelope for `order`."""
    return envelope("DispatchFailed", {"orderId": order, "reason": "carrier_unavailable"})


def broker(harness: Harness) -> KafkaBroker:
    """The service's broker."""
    assert harness.kafka is not None
    return harness.kafka


def group_of(topic: str) -> str:
    """The service's consumer group on `topic`."""
    return {ORDER_EVENTS: ORDER_GROUP, FULFILMENT_EVENTS: FULFILMENT_GROUP}[topic]


def sent(harness: Harness, topic: str, key: str | None, value: str | None) -> int:
    """Sends one record and waits until the service's group has committed past it: the
    Scala consumers commit only after handling, so its outcome is there to look at.

    Raises:
        AssertionError: not consumed within CONSUMED_WITHIN_S.
    """
    kafka = broker(harness)
    offset = kafka.produce(topic, key, value, {})
    group = group_of(topic)
    deadline = time.monotonic() + CONSUMED_WITHIN_S
    while kafka.committed(group, topic).get(0, -1) <= offset:
        if time.monotonic() >= deadline:
            raise AssertionError(
                f"{topic} record {offset} not consumed by {group} within {CONSUMED_WITHIN_S:g}s"
            )
        time.sleep(0.2)
    return offset


def dead_letters(harness: Harness, topic: str) -> list[Record]:
    """Everything on `<topic>-dlq` now: a committed record's dead letter is already there."""
    return broker(harness).records_now(f"{topic}-dlq")


def captured_json(name: str) -> Any:
    """The JSON body of the capture's `http/<name>.txt`."""
    return load_exchange(name, service=SERVICE).json()

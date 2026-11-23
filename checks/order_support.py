# SPDX-License-Identifier: MIT

"""Shared by order-service's checks (gluon all-Rust Stage A, order): checkouts made through
the API, what inventory-service's and payment-service's stubs were asked, what the store,
the outbox and the audit hold, and events sent to its consumers."""

import json
import time
import uuid
from typing import Any

import psycopg
from support import JSON, answered, call

from gluon_contract.capture import load_exchange
from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse
from gluon_contract.http_stub import HttpStub, StubRequest
from gluon_contract.kafka import KafkaBroker, Record
from gluon_contract.services import DECLINING_METHOD, OUT_OF_STOCK, UNKNOWN_METHOD

SERVICE = "order-service"
MISSING = "00000000-0000-4000-8000-000000000000"
"""A well-formed id nothing has (the capture's)."""
ORIGIN = {"Origin": "http://localhost:5173"}
"""gshop's dev origin, as the capture sends it."""
TOKEN = "dev-operator-token"
"""`operator-auth.token`'s default (application.conf), which the harness leaves set."""
OPERATOR = "dev-operator"
"""`operator-auth.operator-id`'s default."""

METHOD = "9b2e4c7a-1f3d-4a6b-8c5e-2d7f0a1b3c4e"
"""A payment method payment-service's stub authorizes."""
DECLINING = DECLINING_METHOD
UNKNOWN = UNKNOWN_METHOD
ADDRESS = {
    "line1": "1 Example Street",
    "line2": "Flat 2",
    "city": "London",
    "postalCode": "EC1A 1AA",
    "country": "GB",
}
ITEMS = [
    {"sku": "SKU-MUG-001", "productName": "Gluon Mug", "unitPriceCents": 1299, "quantity": 2},
    {"sku": "SKU-CUP-002", "productName": "Cup", "unitPriceCents": 500, "quantity": 1},
]
"""The capture's two lines: 3098 in all."""
TOTAL = 3098
OUT = f"{OUT_OF_STOCK}-1"
"""A SKU inventory-service's stub can't reserve."""

PAYMENT_EVENTS = "payment-events"
PAYMENT_GROUP = "order-service-payment-events"
FULFILMENT_EVENTS = "fulfilment-events"
FULFILMENT_GROUP = "order-service-fulfilment-events"
"""The topics and groups, as the capture's kafka/consumer-groups.txt names them."""

CONSUMED_WITHIN_S = 30.0
"""How long a check waits for the group to commit past its record."""

type Db = psycopg.Connection[tuple[Any, ...]]


def new_customer() -> str:
    """A customer no other check uses."""
    return str(uuid.uuid4())


def checkout_body(**changes: Any) -> bytes:
    """A `POST /orders` body: the capture's lines, address and method for a fresh customer."""
    body = {
        "customerId": new_customer(),
        "items": ITEMS,
        "shippingAddress": ADDRESS,
        "paymentMethodId": METHOD,
    }
    return json.dumps(body | changes).encode()


def checkout(harness: Harness, **changes: Any) -> HttpResponse:
    """`POST /orders`, as it answers."""
    return call(harness, "POST", "/orders", body=checkout_body(**changes), headers=JSON)


def placed(harness: Harness, **changes: Any) -> dict[str, Any]:
    """A fresh order placed (201); its body."""
    order: dict[str, Any] = answered(checkout(harness, **changes), 201, "POST /orders").json()
    return order


def order_id(harness: Harness, **changes: Any) -> str:
    """A fresh order placed (201); its id."""
    return str(placed(harness, **changes)["id"])


def get_order(harness: Harness, order: str) -> dict[str, Any]:
    """`GET /orders/{order}` (200); its body."""
    found: dict[str, Any] = answered(
        call(harness, "GET", f"/orders/{order}"), 200, f"GET /orders/{order}"
    ).json()
    return found


def status_of(harness: Harness, order: str) -> str:
    """The order's status, as `GET /orders/{order}` answers."""
    return str(get_order(harness, order)["status"])


def cancel(
    harness: Harness,
    order: str,
    status: str = "cancelled",
    *,
    authorization: str | None = None,
    method: str = "PATCH",
) -> HttpResponse:
    """`PATCH` (or `PUT`) `/orders/{order}` {status}, as it answers."""
    headers = dict(JSON)
    if authorization is not None:
        headers["Authorization"] = authorization
    body = json.dumps({"status": status}).encode()
    return call(harness, method, f"/orders/{order}", body=body, headers=headers)


def stub(harness: Harness, service: str) -> HttpStub:
    """The stub standing in for `service`."""
    return harness.stubs[service]


def asked(harness: Harness, service: str, order: str) -> list[StubRequest]:
    """What `service`'s stub was asked about `order`: its path or its body names it."""
    return [
        request
        for request in stub(harness, service).requests()
        if order in request.path or order.encode() in request.body
    ]


def unavailable(method: str, path: str, body: bytes) -> tuple[int, bytes] | None:
    """Every write answered 503: a callee unavailable."""
    return 503, b""


def reserve_unavailable(method: str, path: str, body: bytes) -> tuple[int, bytes] | None:
    """A reserve answered 503; a release as usual."""
    return (503, b"") if path == "/inventorys/order-reservations" else None


def release_unavailable(method: str, path: str, body: bytes) -> tuple[int, bytes] | None:
    """A release answered 503; a reserve as usual."""
    return (503, b"") if path.endswith("/release") else None


def releases(harness: Harness, order: str) -> int:
    """How many times inventory-service's stub was asked to release `order`."""
    path = f"/inventorys/order-reservations/{order}/release"
    return sum(
        1
        for request in asked(harness, "inventory-service", order)
        if (request.method, request.path) == ("POST", path)
    )


def orders_of(db: Db, customer: str) -> int:
    """How many orders the store holds for `customer`."""
    row = db.execute('select count(*) from "order" where customer_id = %s', (customer,)).fetchone()
    assert row is not None
    return int(row[0])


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


def audit(db: Db, order: str) -> tuple[str, str, str] | None:
    """The order's cancellation audit (actor_type, actor_id, reason), or None."""
    row = db.execute(
        "select actor_type, actor_id, reason from order_cancellation_audit where order_id = %s",
        (order,),
    ).fetchone()
    return None if row is None else (str(row[0]), str(row[1]), str(row[2]))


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
            "timestamp": "2026-11-23T10:00:00Z",
            "source": "contract",
            "correlationId": str(uuid.uuid4()),
            "payload": payload,
        }
    )


def captured(order: str) -> str:
    """A PaymentCaptured envelope for `order` (the capture's payload)."""
    payload = {"orderId": order, "amountCents": TOTAL, "timestamp": "2026-11-23T10:00:00Z"}
    return envelope("PaymentCaptured", payload)


def capture_failed(order: str, reason: str = "capture_declined") -> str:
    """A PaymentFailed envelope for `order`."""
    payload = {
        "orderId": order,
        "paymentId": "9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d",
        "amountCents": TOTAL,
        "reason": reason,
        "timestamp": "2026-11-23T10:00:00Z",
    }
    return envelope("PaymentFailed", payload)


def expired(order: str) -> str:
    """A PaymentAuthorizationExpired envelope for `order`."""
    return envelope(
        "PaymentAuthorizationExpired", {"orderId": order, "timestamp": "2026-11-23T10:00:00Z"}
    )


DISPATCHED_ITEMS = [
    {"sku": "SKU-MUG-001", "productName": "Gluon Mug", "quantity": 2, "unitPriceCents": 1299}
]


def dispatched(order: str) -> str:
    """A DispatchConfirmed envelope for `order`, with its item snapshot."""
    payload = {"orderId": order, "trackingNo": "TRK-1", "items": DISPATCHED_ITEMS}
    return envelope("DispatchConfirmed", payload)


def dispatch_failed(order: str) -> str:
    """A DispatchFailed envelope for `order`."""
    return envelope("DispatchFailed", {"orderId": order, "reason": "carrier_unavailable"})


def broker(harness: Harness) -> KafkaBroker:
    """The service's broker."""
    assert harness.kafka is not None
    return harness.kafka


def group_of(topic: str) -> str:
    """The service's consumer group on `topic`."""
    return {PAYMENT_EVENTS: PAYMENT_GROUP, FULFILMENT_EVENTS: FULFILMENT_GROUP}[topic]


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

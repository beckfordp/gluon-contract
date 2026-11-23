# SPDX-License-Identifier: MIT

"""Shared by fulfilment-service's checks (gluon all-Rust Stage A, fulfilment): tasks made
through its `payment-events` consumer (order-service's stub answering the lookup), read
back through the list, the operator steps, what the outbox holds, and events sent to its
consumers."""

import json
import time
import uuid
from typing import Any

import psycopg
from support import JSON, answered, call

from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse
from gluon_contract.http_stub import HttpStub, StubRequest
from gluon_contract.kafka import KafkaBroker, Record
from gluon_contract.services import ORDER_FOUND, ORDER_NO_ADDRESS

SERVICE = "fulfilment-service"
MISSING = "00000000-0000-4000-8000-000000000000"
"""A well-formed id nothing has (the capture's)."""
ORIGIN = {"Origin": "http://localhost:5173"}
"""gshop's dev origin, as the capture sends it."""
TOKEN = "dev-operator-token"
"""`operator-auth.token`'s default (application.conf), which the harness leaves set."""
OPERATOR = "dev-operator"
"""`operator-auth.operator-id`'s default."""

ITEMS = [
    {"sku": "SKU-FUL-001", "productName": "Fulfilment Mug", "quantity": 2, "unitPriceCents": 1250},
    {"sku": "SKU-FUL-002", "productName": "Fulfilment Cup", "quantity": 1, "unitPriceCents": 500},
]
"""The lines order-service's stub answers with, as a task snapshots them."""
ADDRESS = {
    "line1": "1 High Street",
    "line2": "Flat 2",
    "city": "London",
    "postalCode": "SW1A 1AA",
    "country": "GB",
}
"""The shipping address order-service's stub answers with."""

PAYMENT_EVENTS = "payment-events"
PAYMENT_GROUP = "fulfilment-service-payment-events"
ORDER_EVENTS = "order-events"
ORDER_GROUP = "fulfilment-service-order-events"
"""The topics and groups, as the capture's kafka/consumer-groups.txt names them."""

CONSUMED_WITHIN_S = 30.0
"""How long a check waits for the group to commit past its record."""

type Db = psycopg.Connection[tuple[Any, ...]]


def new_order(prefix: str = ORDER_FOUND) -> str:
    """An order id no other check uses, one order-service's stub finds (by its prefix)."""
    return f"{prefix}{str(uuid.uuid4())[8:]}"


def unaddressed_order() -> str:
    """An order id order-service's stub finds without a shipping address."""
    return new_order(ORDER_NO_ADDRESS)


def unknown_order() -> str:
    """An order id order-service's stub doesn't find (404)."""
    return str(uuid.uuid4())


def tasks(harness: Harness, state: str | None = None) -> list[dict[str, Any]]:
    """`GET /fulfilment-tasks[?state=]` (200); its body."""
    path = "/fulfilment-tasks" if state is None else f"/fulfilment-tasks?state={state}"
    found: list[dict[str, Any]] = answered(call(harness, "GET", path), 200, f"GET {path}").json()
    return found


def task_of(harness: Harness, order: str) -> dict[str, Any] | None:
    """The order's task, as the list answers, or None."""
    return next((task for task in tasks(harness) if task["orderId"] == order), None)


def state_of(harness: Harness, order: str) -> str | None:
    """The order's task's state, or None without one."""
    task = task_of(harness, order)
    return None if task is None else str(task["state"])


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


def authorized(order: str) -> str:
    """A PaymentAuthorized envelope for `order` (the capture's payload)."""
    payload = {
        "orderId": order,
        "authId": "auth-1",
        "expiresAt": "2026-11-30T10:00:00Z",
        "timestamp": "2026-11-23T10:00:00Z",
    }
    return envelope("PaymentAuthorized", payload)


def cancelled(order: str, reason: str | None = "customer") -> str:
    """An OrderCancelled envelope for `order` (order-service's payload; reason optional)."""
    payload: dict[str, Any] = {
        "orderId": order,
        "customerId": "7d1e4b2a-9c3f-4e8a-b5d6-1f2a3b4c5d6e",
        "timestamp": "2026-11-23T10:00:00Z",
    }
    if reason is not None:
        payload["reason"] = reason
        payload["actor"] = {"type": "customer", "id": payload["customerId"]}
    return envelope("OrderCancelled", payload)


def broker(harness: Harness) -> KafkaBroker:
    """The service's broker."""
    assert harness.kafka is not None
    return harness.kafka


def sent(harness: Harness, topic: str, key: str | None, value: str | None) -> int:
    """Sends one record and waits until the service's group has committed past it: the
    Scala consumers commit only after handling, so its outcome is there to look at.

    Raises:
        AssertionError: not consumed within CONSUMED_WITHIN_S.
    """
    kafka = broker(harness)
    offset = kafka.produce(topic, key, value, {})
    group = {PAYMENT_EVENTS: PAYMENT_GROUP, ORDER_EVENTS: ORDER_GROUP}[topic]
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


def new_task(harness: Harness) -> str:
    """A fresh PENDING task, made by a PaymentAuthorized; its order id. Lists first, a route
    the skeleton doesn't serve, so a skeleton is red for its 404."""
    tasks(harness, "PENDING")
    order = new_order()
    sent(harness, PAYMENT_EVENTS, order, authorized(order))
    assert state_of(harness, order) == "PENDING", f"no PENDING task for {order}"
    return order


RECOVERS_WITHIN_S = 60.0
"""How long a check waits for lookups to work again after order-service failing (Scala's
order client opens its breaker after five failures, for 30 s)."""


def recovered(harness: Harness) -> None:
    """Waits until a PaymentAuthorized makes a task again: a breaker the check opened has
    closed, so the checks after it see order-service answering.

    Raises:
        AssertionError: no task made within RECOVERS_WITHIN_S.
    """
    deadline = time.monotonic() + RECOVERS_WITHIN_S
    while True:
        order = new_order()
        sent(harness, PAYMENT_EVENTS, order, authorized(order))
        if task_of(harness, order) is not None:
            return
        if time.monotonic() >= deadline:
            raise AssertionError(
                f"no task made within {RECOVERS_WITHIN_S:g}s of order-service back"
            )
        time.sleep(2.0)


def step(harness: Harness, order: str, action: str, body: Any = None) -> HttpResponse:
    """`POST /fulfilment-tasks/{order}/{action}` [with a JSON body], as it answers."""
    path = f"/fulfilment-tasks/{order}/{action}"
    if body is None:
        return call(harness, "POST", path)
    raw = body if isinstance(body, bytes) else json.dumps(body).encode()
    return call(harness, "POST", path, body=raw, headers=JSON)


def moved(harness: Harness, order: str, action: str, body: Any = None) -> dict[str, Any]:
    """An operator step that succeeds (200); the task it answers with."""
    task: dict[str, Any] = answered(step(harness, order, action, body), 200, action).json()
    return task


def packed(harness: Harness) -> str:
    """A fresh task moved to PACKED; its order id."""
    order = new_task(harness)
    moved(harness, order, "start-picking")
    moved(harness, order, "pack")
    return order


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


def stub(harness: Harness) -> HttpStub:
    """The stub standing in for order-service."""
    return harness.stubs["order-service"]


def lookups(harness: Harness, order: str) -> list[StubRequest]:
    """What order-service's stub was asked about `order`."""
    return [request for request in stub(harness).requests() if order in request.path]


def flags(harness: Harness, order: str) -> list[dict[str, Any]]:
    """The order's reconciliation flags."""
    response = call(harness, "GET", f"/reconciliations?orderId={order}")
    found: list[dict[str, Any]] = answered(response, 200, "GET /reconciliations").json()
    return found

# SPDX-License-Identifier: MIT

"""Shared by inventory-service's checks (gluon all-Rust Stage A, inventory): stock and
reservations made through the API, events sent to its consumers, and the capture's
bodies."""

import json
import time
import uuid
from typing import Any

from support import JSON, answered, call

from gluon_contract.capture import load_exchange
from gluon_contract.harness import Harness
from gluon_contract.kafka import KafkaBroker, Record

SERVICE = "inventory-service"
MISSING = "00000000-0000-4000-8000-000000000000"
"""A well-formed id nothing has (the capture's)."""
ORIGIN = {"Origin": "http://localhost:5173"}
"""gshop's dev origin, as the capture sends it."""
RESERVATIONS = "/inventorys/order-reservations"
TOKEN = "dev-operator-token"
"""`operator-auth.token`'s default (application.conf), which the harness leaves set."""

ORDER_EVENTS = "order-events"
ORDER_GROUP = "inventory-service-order-events"
FULFILMENT_EVENTS = "fulfilment-events"
FULFILMENT_GROUP = "inventory-service-fulfilment-events"
"""The topics and groups, as the capture's kafka/consumer-groups.txt names them."""

CONSUMED_WITHIN_S = 30.0
"""How long a check waits for the group to commit past its record."""


def fresh_sku() -> str:
    """A sku no other check uses."""
    return f"SKU-{uuid.uuid4().hex[:8]}"


def new_stock(harness: Harness, quantity: int = 10, sku: str | None = None) -> dict[str, Any]:
    """A fresh stock record, as `POST /inventorys` answers it."""
    body = json.dumps({"sku": sku or fresh_sku(), "quantityAvailable": quantity}).encode()
    response = call(harness, "POST", "/inventorys", body=body, headers=JSON)
    created: dict[str, Any] = answered(response, 201, "POST /inventorys").json()
    return created


def stock_of(harness: Harness, sku: str) -> tuple[int, int]:
    """(quantityAvailable, quantityReserved) of `sku`, by the list's sku filter."""
    response = answered(call(harness, "GET", f"/inventorys?sku={sku}"), 200, "GET ?sku")
    [found] = response.json()
    return found["quantityAvailable"], found["quantityReserved"]


def line(sku: str, quantity: int, item: str | None = None) -> dict[str, Any]:
    """One requested line, a fresh orderItemId unless given."""
    return {"orderItemId": item or str(uuid.uuid4()), "sku": sku, "quantity": quantity}


def reserve_body(order: str, *lines: dict[str, Any]) -> bytes:
    """A reservation body."""
    return json.dumps({"orderId": order, "items": list(lines)}).encode()


def reserve(harness: Harness, order: str, *lines: dict[str, Any]) -> Any:
    """`POST /inventorys/order-reservations`, as it answers."""
    return call(harness, "POST", RESERVATIONS, body=reserve_body(order, *lines), headers=JSON)


def reserved(harness: Harness, *lines: dict[str, Any]) -> str:
    """A fresh order holding `lines` (201); its id."""
    order = str(uuid.uuid4())
    answered(reserve(harness, order, *lines), 201, "reserve")
    return order


def ledger(harness: Harness, order: str) -> list[dict[str, Any]]:
    """The order's ledger rows."""
    response = call(harness, "GET", f"{RESERVATIONS}?orderId={order}")
    rows: list[dict[str, Any]] = answered(response, 200, "GET ledger").json()
    return rows


def release(harness: Harness, order: str) -> None:
    """`POST …/{order}/release`: 204."""
    answered(call(harness, "POST", f"{RESERVATIONS}/{order}/release"), 204, "release")


def flags(harness: Harness, order: str) -> list[dict[str, Any]]:
    """The order's reconciliation flags."""
    response = call(harness, "GET", f"/reconciliations?orderId={order}")
    found: list[dict[str, Any]] = answered(response, 200, "GET /reconciliations").json()
    return found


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


def dispatched(order: str) -> str:
    """A DispatchConfirmed envelope for `order`."""
    return envelope("DispatchConfirmed", {"orderId": order, "trackingNo": "TRK-1"})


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

# SPDX-License-Identifier: MIT

"""order-service, functional (gluon all-Rust Stage A, order): what gshop, the admin
screens, notification-service's order lookup and readiness rely on — checkout (validated,
reserved with inventory-service, authorized with payment-service, saved `authorized`) and
each way it fails, an order, a customer's cached history, the admin list, cancel with the
`OrderCancelled` it writes and its audit, delete, the reconciliation queue, readiness and
CORS.

Expectations come from the reference: the capture `contracts/order-service/20261123`
(`http/*.txt`, `db/*.txt`, `redis/*.txt`, `stubs/*.txt`) and the Scala `OrderRoutes`,
`ReconciliationRoutes`, `Address`, `GuestEmail`, `Pricing`, `OperatorAuth`. inventory and
payment are the harness's stubs (gluon_contract.services). Each check starts with a request
to a route the skeleton doesn't serve, so a skeleton is red for its 404.
"""

import json
from typing import Any

import pytest
from order_support import (
    ADDRESS,
    DECLINING,
    ITEMS,
    METHOD,
    MISSING,
    OPERATOR,
    ORIGIN,
    OUT,
    TOKEN,
    TOTAL,
    UNKNOWN,
    Db,
    asked,
    audit,
    cancel,
    checkout,
    event_types,
    get_order,
    new_customer,
    order_id,
    orders_of,
    outbox,
    placed,
    releases,
    reserve_unavailable,
    stub,
    unavailable,
)
from support import JSON, answered, call, probe

from gluon_contract.formats import is_uuid
from gluon_contract.harness import Harness

pytestmark = pytest.mark.service("order-service")
"""order-service's contract: deselected in a run for another service (RPN-3)."""

PROBE_TIMEOUT_S = 5.0
HISTORY_TTL_S = 60
"""`redis.history-ttl-seconds`' default (application.conf); gluon-local doesn't set it."""
ORDER_FIELDS = {
    "id",
    "customerId",
    "totalCents",
    "status",
    "items",
    "createdAt",
    "updatedAt",
    "shippingAddress",
}


def error_of(response: Any) -> str:
    """The `error` of a JSON error body."""
    return str(response.json()["error"])


def history(harness: Harness, customer: str) -> list[dict[str, Any]]:
    """`GET /orders?customerId=` (200); the list."""
    found: list[dict[str, Any]] = answered(
        call(harness, "GET", f"/orders?customerId={customer}"), 200, "GET /orders"
    ).json()
    return found


@pytest.mark.behaviour("ORDER-F1")
def test_a_checkout_reserves_authorizes_and_saves_the_order_authorized(harness: Harness) -> None:
    """201 with the order `authorized`, its lines as sent, its total and shipping address;
    inventory was asked to reserve every line by orderItemId, payment to authorize the
    total on the method; `GET` finds it.

    Source: capture http/checkout-201.txt, stubs/*.txt; Scala OrderRoutes.serverEndpoint.
    """
    customer = new_customer()
    order = answered(checkout(harness, customerId=customer), 201, "POST /orders").json()
    assert ORDER_FIELDS <= set(order) <= ORDER_FIELDS | {"guestEmail"}
    assert is_uuid(order["id"])
    assert (order["customerId"], order["totalCents"], order["status"]) == (
        customer,
        TOTAL,
        "authorized",
    )
    assert order["shippingAddress"] == ADDRESS
    assert order["createdAt"] == order["updatedAt"]
    lines = [{k: v for k, v in item.items() if k != "id"} for item in order["items"]]
    assert lines == ITEMS
    assert all(is_uuid(item["id"]) for item in order["items"])
    (reserve,) = asked(harness, "inventory-service", order["id"])
    assert (reserve.method, reserve.path) == ("POST", "/inventorys/order-reservations")
    assert json.loads(reserve.body) == {
        "orderId": order["id"],
        "items": [
            {"orderItemId": item["id"], "sku": item["sku"], "quantity": item["quantity"]}
            for item in order["items"]
        ],
    }
    (authorize,) = asked(harness, "payment-service", order["id"])
    assert (authorize.method, authorize.path) == ("POST", "/payments/authorize")
    assert json.loads(authorize.body) == {
        "orderId": order["id"],
        "amountCents": TOTAL,
        "paymentMethodId": METHOD,
    }
    found = get_order(harness, order["id"])
    assert found["status"] == "authorized"
    assert "guestEmail" not in found or found["guestEmail"] is None


@pytest.mark.behaviour("ORDER-F1")
def test_a_guest_email_is_trimmed_and_lower_cased_and_a_blank_one_absent(
    harness: Harness,
) -> None:
    """`email` becomes `guestEmail`, trimmed and lower-cased; a blank one is absent; no
    line2 is fine.

    Source: capture http/checkout-201-guest.txt, get-200-guest.txt, checkout-201-email-blank.txt,
    checkout-201-no-line2.txt; Scala GuestEmail.normalize.
    """
    guest = placed(harness, email="  Guest@Example.COM ")
    assert guest["guestEmail"] == "guest@example.com"
    assert get_order(harness, guest["id"])["guestEmail"] == "guest@example.com"
    blank = placed(harness, email="  ")
    assert blank.get("guestEmail") is None
    plain = {k: v for k, v in ADDRESS.items() if k != "line2"}
    no_line2 = placed(harness, shippingAddress=plain)
    assert no_line2["shippingAddress"]["line1"] == ADDRESS["line1"]
    assert no_line2["shippingAddress"].get("line2") is None


@pytest.mark.behaviour("ORDER-F2")
@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"items": []}, "Order must have at least one item"),
        (
            {"items": [{"sku": "SKU-A", "productName": "A", "unitPriceCents": 100, "quantity": 0}]},
            "quantity must be positive, got 0 for sku 'SKU-A'",
        ),
        (
            {"items": [{"sku": "SKU-A", "productName": "A", "unitPriceCents": -1, "quantity": 1}]},
            "unitPriceCents must be non-negative, got -1 for sku 'SKU-A'",
        ),
        (
            {
                "items": [
                    {
                        "sku": "SKU-A",
                        "productName": "A",
                        "unitPriceCents": 2147483647,
                        "quantity": 2,
                    }
                ]
            },
            "order total exceeds the wire contract's Int range: 4294967294",
        ),
        ({"shippingAddress": ADDRESS | {"line1": " "}}, "line1 is required"),
        ({"shippingAddress": ADDRESS | {"city": ""}}, "city is required"),
        ({"shippingAddress": ADDRESS | {"postalCode": " "}}, "postalCode is required"),
        (
            {"shippingAddress": ADDRESS | {"country": "gb"}},
            "country must be an ISO 3166-1 alpha-2 code",
        ),
        ({"paymentMethodId": "nope"}, "paymentMethodId must be a UUID"),
        ({"email": "not-an-email"}, "email must be a valid email address"),
        (
            {
                "items": [
                    {"sku": "SKU-A", "productName": "A", "unitPriceCents": 100, "quantity": 0}
                ],
                "shippingAddress": ADDRESS | {"country": "gb"},
            },
            "quantity must be positive, got 0 for sku 'SKU-A'",
        ),
    ],
)
def test_a_checkout_that_fails_validation_is_400_and_calls_nothing(
    harness: Harness, db: Db, changes: dict[str, Any], reason: str
) -> None:
    """400 with its JSON reason (the first: items, then the address, method and email);
    neither callee asked, nothing saved.

    Source: capture http/checkout-400-*.txt, db/orders-after-checkout.txt; Scala
    validateCheckout, Pricing.totalCents, Address.validate, GuestEmail.normalize.
    """
    customer = new_customer()
    response = checkout(harness, customerId=customer, **changes)
    answered(response, 400, f"POST /orders {changes}")
    assert response.json() == {"error": reason}
    assert asked(harness, "inventory-service", customer) == []
    assert asked(harness, "payment-service", customer) == []
    assert orders_of(db, customer) == 0


@pytest.mark.behaviour("ORDER-F2")
def test_an_undecodable_checkout_is_400(harness: Harness) -> None:
    """A body that isn't JSON, or lacks a required field, is 400.

    Source: capture http/checkout-400-body-*.txt.
    """
    for body in (b'{"customerId":', json.dumps({"customerId": "c", "items": ITEMS}).encode()):
        answered(call(harness, "POST", "/orders", body=body, headers=JSON), 400, f"{body!r}")


@pytest.mark.behaviour("ORDER-F3")
def test_lines_inventory_cant_reserve_are_409_and_nothing_else_happens(
    harness: Harness, db: Db
) -> None:
    """409 {error "Insufficient stock", reservationFailures [{sku, reason}]} for the lines
    inventory refused; payment not asked, nothing released, nothing saved.

    Source: capture http/checkout-409-stock.txt, stubs/*.txt.
    """
    customer = new_customer()
    lines = [
        {"sku": "SKU-A", "productName": "A", "unitPriceCents": 100, "quantity": 1},
        {"sku": OUT, "productName": "B", "unitPriceCents": 100, "quantity": 3},
    ]
    response = checkout(harness, customerId=customer, items=lines)
    answered(response, 409, "POST /orders, out of stock")
    assert response.json() == {
        "error": "Insufficient stock",
        "reservationFailures": [{"sku": OUT, "reason": "insufficient_stock"}],
    }
    (reserve,) = [
        r for r in stub(harness, "inventory-service").requests() if OUT.encode() in r.body
    ]
    rejected = json.loads(reserve.body)["orderId"]
    assert releases(harness, rejected) == 0
    assert asked(harness, "payment-service", rejected) == []
    assert orders_of(db, customer) == 0


def rejected_order(harness: Harness, method: str) -> str:
    """The orderId of the last authorize payment-service's stub got for `method`."""
    tried = [
        json.loads(r.body)
        for r in stub(harness, "payment-service").requests()
        if method.encode() in r.body
    ]
    return str(tried[-1]["orderId"])


@pytest.mark.behaviour("ORDER-F4")
def test_a_declined_or_unknown_method_releases_the_stock_and_saves_nothing(
    harness: Harness, db: Db
) -> None:
    """Declined: 402 {error "Payment declined", paymentFailure {reason}}; an unknown method
    400 "Payment method not found"; each releases the reservation; nothing saved.

    Source: capture http/checkout-402-declined.txt, checkout-400-method-unknown.txt,
    stubs/inventory-service.txt.
    """
    customer = new_customer()
    declined = checkout(harness, customerId=customer, paymentMethodId=DECLINING)
    answered(declined, 402, "POST /orders, declined")
    assert declined.json() == {
        "error": "Payment declined",
        "paymentFailure": {"reason": "insufficient_funds"},
    }
    assert releases(harness, rejected_order(harness, DECLINING)) == 1
    unknown = checkout(harness, customerId=customer, paymentMethodId=UNKNOWN)
    answered(unknown, 400, "POST /orders, unknown method")
    assert unknown.json() == {"error": "Payment method not found"}
    assert releases(harness, rejected_order(harness, UNKNOWN)) == 1
    assert orders_of(db, customer) == 0


@pytest.mark.behaviour("ORDER-F4")
def test_a_callee_unavailable_is_503_and_releases_the_stock(harness: Harness, db: Db) -> None:
    """payment-service answering 503: 503 "Payment service unavailable"; inventory-service
    answering 503: 503 "Inventory service unavailable"; each releases; nothing saved.

    Source: capture http/checkout-503-*.txt, stubs/inventory-service.txt.
    """
    customer = new_customer()
    placed(harness)  # the skeleton is red for its 404 here
    with stub(harness, "payment-service").answering_writes(unavailable):
        response = checkout(harness, customerId=customer)
    answered(response, 503, "POST /orders, payment unavailable")
    assert response.json() == {"error": "Payment service unavailable"}
    assert releases(harness, rejected_order(harness, METHOD)) >= 1
    inventory = stub(harness, "inventory-service")
    before = len(inventory.requests())
    with inventory.answering_writes(reserve_unavailable):
        response = checkout(harness, customerId=customer)
    answered(response, 503, "POST /orders, inventory unavailable")
    assert response.json() == {"error": "Inventory service unavailable"}
    tried = inventory.requests()[before:]
    reserved = json.loads(tried[0].body)["orderId"]
    assert any(r.path.endswith(f"/{reserved}/release") for r in tried)
    assert orders_of(db, customer) == 0


@pytest.mark.behaviour("ORDER-F5")
def test_an_order_is_found_by_id_with_its_items_by_sku(harness: Harness) -> None:
    """`GET /orders/{id}`: the order with its items by SKU; an id nothing has 404 "Order not
    found"; a malformed id 400.

    Source: capture http/get-*.txt; Scala selectOrderItems (ORDER BY sku).
    """
    order = placed(harness)
    found = get_order(harness, order["id"])
    assert {k: found[k] for k in ("id", "customerId", "totalCents", "status")} == {
        k: order[k] for k in ("id", "customerId", "totalCents", "status")
    }
    assert [item["sku"] for item in found["items"]] == ["SKU-CUP-002", "SKU-MUG-001"]
    assert sorted(found["items"], key=lambda i: i["sku"]) == sorted(
        order["items"], key=lambda i: i["sku"]
    )
    missing = answered(call(harness, "GET", f"/orders/{MISSING}"), 404, "GET missing")
    assert missing.json() == {"error": "Order not found"}
    answered(call(harness, "GET", "/orders/not-a-uuid"), 400, "GET malformed id")


@pytest.mark.behaviour("ORDER-F6")
def test_a_customers_history_is_newest_first_and_cached_until_its_entry_goes(
    harness: Harness,
) -> None:
    """Newest first, stored at order-history:v2:<customerId> for 60 s; an order placed
    since isn't in the cached list; once the entry is gone, it is. An unknown customer's
    is empty; no customerId 400.

    Source: capture http/history-*.txt, redis/keys.txt, ttl.txt, value.txt (TTL-only
    freshness).
    """
    customer = new_customer()
    first = order_id(harness, customerId=customer)
    second = order_id(harness, customerId=customer)
    assert harness.redis is not None
    listed = history(harness, customer)
    assert [o["id"] for o in listed] == [second, first]
    key = f"order-history:v2:{customer}"
    assert 0 < int(harness.redis.command("TTL", key)) <= HISTORY_TTL_S
    assert json.loads(harness.redis.command("GET", key)) == listed
    third = order_id(harness, customerId=customer)
    assert [o["id"] for o in history(harness, customer)] == [second, first], (
        "a cached history stands until it goes"
    )
    harness.redis.command("DEL", key)
    assert [o["id"] for o in history(harness, customer)] == [third, second, first]
    assert history(harness, new_customer()) == []
    answered(call(harness, "GET", "/orders"), 400, "GET /orders without customerId")


@pytest.mark.behaviour("ORDER-F6")
def test_a_history_the_scala_service_cached_is_served_as_cached(harness: Harness) -> None:
    """A switch keeps Redis: a history in the Scala format is answered as it is.

    Source: capture redis/value.txt (the Scala `List[OrderResponse]`).
    """
    customer = new_customer()
    order_id(harness, customerId=customer)
    assert harness.redis is not None
    scala = captured_history()
    harness.redis.command("SET", f"order-history:v2:{customer}", json.dumps(scala), "EX", "60")
    assert history(harness, customer) == scala


def captured_history() -> list[dict[str, Any]]:
    """The capture's cached history (redis/value.txt)."""
    from gluon_contract.capture import capture_file

    text = capture_file("redis/value.txt", service="order-service").read_text().strip()
    found: list[dict[str, Any]] = json.loads(text)
    return found


@pytest.mark.behaviour("ORDER-F6")
def test_redis_down_the_history_is_read_from_postgres(harness: Harness) -> None:
    """Redis down: the history is answered from Postgres, and readiness stays.

    Source: Scala OrderRoutes.listOrdersServerEndpoint ("falling back to Postgres"; Scala's
    client hangs instead: capture http/history-redis-down.txt, all-Rust decision A13);
    http/health-ready-redis-down.txt.
    """
    customer = new_customer()
    order = order_id(harness, customerId=customer)
    assert harness.redis is not None
    harness.redis.stop()
    try:
        ready = probe(harness, "/health/ready", PROBE_TIMEOUT_S)
        assert ready == 200, f"ready, Redis down: answered {ready}, expected 200"
        response = call(harness, "GET", f"/orders?customerId={customer}", timeout_s=10.0)
        listed = answered(response, 200, "GET /orders, Redis down").json()
        assert [o["id"] for o in listed] == [order]
    finally:
        harness.redis.start_again()


@pytest.mark.behaviour("ORDER-F7")
def test_the_admin_list_is_every_order_newest_first_filtered(harness: Harness) -> None:
    """Every order newest first; `?status` and `?customerId` filter (blank means absent);
    an unknown status 400 "Invalid order status: '<s>'".

    Source: capture http/admin-*.txt; Scala adminListOrdersServerEndpoint.
    """
    customer = new_customer()
    first = order_id(harness, customerId=customer)
    second = order_id(harness, customerId=customer)
    answered(cancel(harness, first), 200, "cancel")
    everything = answered(call(harness, "GET", "/admin/orders"), 200, "GET /admin/orders").json()
    ids = [o["id"] for o in everything]
    assert ids.index(second) < ids.index(first)
    stamps = [o["createdAt"] for o in everything]
    assert stamps == sorted(stamps, reverse=True)
    mine = answered(
        call(harness, "GET", f"/admin/orders?customerId={customer}"), 200, "by customer"
    ).json()
    assert [o["id"] for o in mine] == [second, first]
    authorized = answered(
        call(harness, "GET", f"/admin/orders?status=authorized&customerId={customer}"),
        200,
        "by status",
    ).json()
    assert [o["id"] for o in authorized] == [second]
    blank = answered(
        call(harness, "GET", f"/admin/orders?status=%20&customerId={customer}"), 200, "blank status"
    ).json()
    assert [o["id"] for o in blank] == [second, first]
    unknown = answered(call(harness, "GET", "/admin/orders?status=shipped"), 400, "bad status")
    assert unknown.json() == {"error": "Invalid order status: 'shipped'"}


@pytest.mark.behaviour("ORDER-F8")
def test_a_customer_cancels_an_authorized_order_once(harness: Harness, db: Db) -> None:
    """200 with the order `cancelled`; one `OrderCancelled` {orderId, customerId, timestamp,
    reason customer, actor customer} keyed and correlated by the order, source
    order-service; the audit customer/customer; a repeat 200 with nothing new.

    Source: capture http/cancel-200*.txt, db/outbox.txt, db/cancellation-audit.txt.
    """
    order = placed(harness)
    cancelled = answered(cancel(harness, order["id"]), 200, "PATCH cancel").json()
    assert (cancelled["id"], cancelled["status"]) == (order["id"], "cancelled")
    (row,) = outbox(db, order["id"])
    assert (row["aggregate_id"], row["correlation_id"]) == (order["id"], order["id"])
    envelope = row["envelope"]
    assert (envelope["eventType"], envelope["source"], envelope["correlationId"]) == (
        "OrderCancelled",
        "order-service",
        order["id"],
    )
    assert is_uuid(envelope["eventId"])
    payload = envelope["payload"]
    assert set(payload) == {"orderId", "customerId", "timestamp", "reason", "actor"}
    assert (payload["orderId"], payload["customerId"], payload["reason"]) == (
        order["id"],
        order["customerId"],
        "customer",
    )
    assert payload["actor"] == {"type": "customer", "id": order["customerId"]}
    assert audit(db, order["id"]) == ("customer", order["customerId"], "customer")
    again = answered(cancel(harness, order["id"]), 200, "PATCH cancel again").json()
    assert again["status"] == "cancelled"
    assert event_types(db, order["id"]) == ["OrderCancelled"]


@pytest.mark.behaviour("ORDER-F8")
def test_an_operator_token_cancels_as_the_operator(harness: Harness, db: Db) -> None:
    """`PUT` like `PATCH`; a `Bearer` operator token (scheme any case, token trimmed)
    records reason and actor operator `dev-operator`.

    Source: capture http/cancel-put-200-operator.txt, db/*.txt; Scala OperatorAuth.
    """
    order = order_id(harness)
    response = cancel(harness, order, method="PUT", authorization=f"bearer  {TOKEN} ")
    assert answered(response, 200, "PUT cancel, operator").json()["status"] == "cancelled"
    (row,) = outbox(db, order)
    payload = row["envelope"]["payload"]
    assert (payload["reason"], payload["actor"]) == (
        "operator",
        {"type": "operator", "id": OPERATOR},
    )
    assert audit(db, order) == ("operator", OPERATOR, "operator")


@pytest.mark.behaviour("ORDER-F9")
def test_a_cancel_it_refuses_changes_nothing(harness: Harness, db: Db) -> None:
    """A wrong or non-Bearer token 401 "Invalid operator token"; an unknown status 400
    "Invalid order status: '<s>'"; another known status 409 "Illegal status transition to
    '<s>'"; an id nothing has 404; a malformed id or an undecodable body 400.

    Source: capture http/cancel-4*.txt.
    """
    order = order_id(harness)
    for authorization in ("Bearer wrong", f"Basic {TOKEN}"):
        refused = cancel(harness, order, authorization=authorization)
        answered(refused, 401, authorization)
        assert refused.json() == {"error": "Invalid operator token"}
    unknown = answered(cancel(harness, order, "shipped!"), 400, "unknown status")
    assert unknown.json() == {"error": "Invalid order status: 'shipped!'"}
    other = answered(cancel(harness, order, "confirmed"), 409, "another status")
    assert other.json() == {"error": "Illegal status transition to 'confirmed'"}
    missing = answered(cancel(harness, MISSING), 404, "missing")
    assert missing.json() == {"error": "Order not found"}
    answered(cancel(harness, "not-a-uuid"), 400, "malformed id")
    body = b'{"status":'
    answered(
        call(harness, "PATCH", f"/orders/{order}", body=body, headers=JSON), 400, "undecodable"
    )
    assert get_order(harness, order)["status"] == "authorized"
    assert event_types(db, order) == []


@pytest.mark.behaviour("ORDER-F10")
def test_an_order_is_deleted_without_an_event(harness: Harness, db: Db) -> None:
    """204, then gone (404 for GET and DELETE); no event; a malformed id 400.

    Source: capture http/delete-*.txt.
    """
    order = order_id(harness)
    answered(call(harness, "DELETE", f"/orders/{order}"), 204, "DELETE")
    answered(call(harness, "GET", f"/orders/{order}"), 404, "GET deleted")
    again = answered(call(harness, "DELETE", f"/orders/{order}"), 404, "DELETE again")
    assert again.json() == {"error": "Order not found"}
    answered(call(harness, "DELETE", "/orders/not-a-uuid"), 400, "DELETE malformed id")
    assert outbox(db, order) == []


@pytest.mark.behaviour("ORDER-F17")
def test_reconciliations_are_listed_and_filtered(harness: Harness) -> None:
    """`GET /reconciliations`: newest first, `?status` (open, resolved; another 400 "Invalid
    reconciliation status: only 'resolved' is accepted"), `?orderId` (not a UUID: none).

    Source: capture http/recon-*.txt.
    """
    answered(call(harness, "GET", "/reconciliations"), 200, "GET /reconciliations")
    bad = answered(call(harness, "GET", "/reconciliations?status=closed"), 400, "bad status")
    assert bad.json() == {"error": "Invalid reconciliation status: only 'resolved' is accepted"}
    none = answered(call(harness, "GET", "/reconciliations?orderId=nope"), 200, "orderId nope")
    assert none.json() == []
    for status in ("open", "resolved"):
        listed = answered(
            call(harness, "GET", f"/reconciliations?status={status}"), 200, status
        ).json()
        assert all(flag["status"] == status for flag in listed)
        stamps = [flag["createdAt"] for flag in listed]
        assert stamps == sorted(stamps, reverse=True)


@pytest.mark.behaviour("ORDER-F18")
def test_readiness_follows_postgres(harness: Harness) -> None:
    """Postgres down: not ready within the probe, a read 500; liveness stays.

    Source: capture http/health-*.txt, get-500-postgres-down.txt.
    """
    order_id(harness)
    harness.postgres.stop()
    try:
        ready = probe(harness, "/health/ready", PROBE_TIMEOUT_S)
        assert ready != 200, f"ready, Postgres down: answered {ready}, expected 503 or nothing"
        answered(call(harness, "GET", "/health"), 200, "health, Postgres down")
        read = probe(harness, f"/orders/{MISSING}", 20.0)
        assert read == 500, f"GET, Postgres down: answered {read}, expected 500"
    finally:
        harness.postgres.start()


@pytest.mark.behaviour("ORDER-F18")
def test_gshops_origin_may_call_it_from_the_browser(harness: Harness) -> None:
    """The preflight allows GET, POST, PATCH, PUT and DELETE with Content-Type and
    Authorization for any origin; a simple request carries the allowed origin.

    Source: capture http/cors-*.txt; Scala Cors.
    """
    simple = call(harness, "GET", "/orders/not-a-uuid", headers=ORIGIN)
    answered(simple, 400, "GET malformed id with Origin")
    assert simple.header("access-control-allow-origin") == "*"
    preflight = call(
        harness,
        "OPTIONS",
        f"/orders/{MISSING}",
        headers=ORIGIN
        | {
            "Access-Control-Request-Method": "PATCH",
            "Access-Control-Request-Headers": "Content-Type, Authorization",
        },
    )
    answered(preflight, 200, "preflight")
    methods = {m.strip() for m in str(preflight.header("access-control-allow-methods")).split(",")}
    assert {"GET", "POST", "PATCH", "PUT", "DELETE"} <= methods
    allowed = str(preflight.header("access-control-allow-headers")).lower()
    assert "content-type" in allowed
    assert "authorization" in allowed

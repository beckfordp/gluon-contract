# SPDX-License-Identifier: MIT

"""inventory-service, functional (gluon all-Rust Stage A, inventory): what order-service
(`InventoryClient`: reserve, release), the admin screens (`adminClient.ts`: stock, the
ledger, reconciliations), gshop's stock badges (`inventoryClient.ts`), `seed-demo-data`
and the readiness probe rely on — statuses, fields, quantities and the error reasons —
not the bytes. Its consumers are `test_inventory_events_functional.py`'s.

Expectations come from the reference: the capture `contracts/inventory-service/20261122`
(taken by its `capture.sh`) and the Scala `InventoryRoutes`/`OrderReservationRoutes`/
`ReconciliationRoutes`/`InventoryStore`. Never from the implementation under test.
"""

import json
import uuid

import pytest
from inventory_support import (
    MISSING,
    ORIGIN,
    RESERVATIONS,
    captured_json,
    fresh_sku,
    ledger,
    line,
    new_stock,
    release,
    reserve,
    reserve_body,
    reserved,
    stock_of,
)
from support import JSON, answered, call, probe

from gluon_contract.harness import Harness

pytestmark = pytest.mark.service("inventory-service")
"""inventory-service's contract: deselected in a run for another service (RPN-3)."""

PROBE_TIMEOUT_S = 1.0
"""kubelet's default readiness timeout (the gluon chart sets none)."""

FIELDS = {"id", "sku", "quantityAvailable", "quantityReserved", "createdAt", "updatedAt"}
LEDGER_FIELDS = {
    "orderId",
    "orderItemId",
    "lineNo",
    "sku",
    "quantity",
    "status",
    "reservedAt",
    "releasedAt",
}


def stock_body(sku: object, quantity: object) -> bytes:
    """A create body."""
    return json.dumps({"sku": sku, "quantityAvailable": quantity}).encode()


@pytest.mark.behaviour("INV-F1")
def test_creating_answers_the_stock_and_a_used_sku_is_409(harness: Harness) -> None:
    """201 with the sku, the quantity, nothing reserved and createdAt = updatedAt; the
    same sku again is 409 "Inventory already exists for this sku".

    Source: capture http/create-201*.txt, create-409-duplicate-sku.txt.
    """
    sku = fresh_sku()
    created = new_stock(harness, 0, sku)
    assert set(created) == set(captured_json("create-201")) == FIELDS
    seen = (created["sku"], created["quantityAvailable"], created["quantityReserved"])
    assert seen == (sku, 0, 0)
    assert created["createdAt"] == created["updatedAt"]
    again = call(harness, "POST", "/inventorys", body=stock_body(sku, 1), headers=JSON)
    reason = {"error": "Inventory already exists for this sku"}
    assert answered(again, 409, "POST /inventorys, used sku").json() == reason


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        pytest.param(stock_body(" ", 1), "sku must not be blank", id="sku-blank"),
        pytest.param(
            stock_body("SKU-N", -1), "quantityAvailable must not be negative", id="negative"
        ),
    ],
)
@pytest.mark.behaviour("INV-F2")
def test_invalid_stock_is_refused_with_its_reason(
    harness: Harness, body: bytes, reason: str
) -> None:
    """400 with the JSON reason.

    Source: capture http/create-400-sku-blank.txt, create-400-quantity-negative.txt;
    Scala StockLevels.
    """
    response = call(harness, "POST", "/inventorys", body=body, headers=JSON)
    assert answered(response, 400, "POST /inventorys, invalid").json() == {"error": reason}


@pytest.mark.behaviour("INV-F2")
def test_an_undecodable_stock_body_is_400(harness: Harness) -> None:
    """Malformed JSON or a missing field is 400.

    Source: capture http/create-400-body-*.txt.
    """
    for body in (b'{"sku":', b'{"sku":"SKU-N"}'):
        response = call(harness, "POST", "/inventorys", body=body, headers=JSON)
        answered(response, 400, f"POST /inventorys {body!r}")


@pytest.mark.behaviour("INV-F3")
def test_reading_answers_the_stock_a_missing_one_404(harness: Harness) -> None:
    """GET answers what was created; an id nothing has is 404 "Inventory not found"; a
    malformed id 400.

    Source: capture http/get-200.txt, get-404.txt, get-400-malformed-id.txt.
    """
    created = new_stock(harness, 4)
    found = answered(call(harness, "GET", f"/inventorys/{created['id']}"), 200, "GET")
    assert found.json() == created
    missing = answered(call(harness, "GET", f"/inventorys/{MISSING}"), 404, "GET missing")
    assert missing.json() == {"error": "Inventory not found"}
    answered(call(harness, "GET", "/inventorys/not-a-uuid"), 400, "GET malformed id")


@pytest.mark.behaviour("INV-F4")
def test_patch_and_put_set_the_available_quantity(harness: Harness) -> None:
    """PATCH and PUT set quantityAvailable (sku and quantityReserved kept, updatedAt
    moves); a negative one is 400, a missing record 404, a body without it 400.

    Source: capture http/patch-*.txt, put-200.txt.
    """
    created = new_stock(harness, 4)
    path = f"/inventorys/{created['id']}"
    for method, quantity in (("PATCH", 12), ("PUT", 7)):
        body = json.dumps({"quantityAvailable": quantity}).encode()
        updated = answered(call(harness, method, path, body=body, headers=JSON), 200, method)
        got = updated.json()
        seen = (got["sku"], got["quantityAvailable"], got["quantityReserved"])
        assert seen == (created["sku"], quantity, 0)
        assert got["createdAt"] == created["createdAt"]
        assert got["updatedAt"] != created["updatedAt"]
    negative = json.dumps({"quantityAvailable": -1}).encode()
    response = call(harness, "PATCH", path, body=negative, headers=JSON)
    reason = {"error": "quantityAvailable must not be negative"}
    assert answered(response, 400, "PATCH negative").json() == reason
    one = json.dumps({"quantityAvailable": 1}).encode()
    response = call(harness, "PATCH", f"/inventorys/{MISSING}", body=one, headers=JSON)
    assert answered(response, 404, "PATCH missing").json() == {"error": "Inventory not found"}
    answered(call(harness, "PATCH", path, body=b"{}", headers=JSON), 400, "PATCH {}")


@pytest.mark.behaviour("INV-F5")
def test_deleting_is_204_then_it_is_gone(harness: Harness) -> None:
    """204, then 404 on read and on a second delete.

    Source: capture http/delete-204.txt, delete-404.txt.
    """
    created = new_stock(harness, 0)
    path = f"/inventorys/{created['id']}"
    answered(call(harness, "DELETE", path), 204, "DELETE")
    answered(call(harness, "GET", path), 404, "GET deleted")
    gone = answered(call(harness, "DELETE", path), 404, "DELETE again")
    assert gone.json() == {"error": "Inventory not found"}


@pytest.mark.behaviour("INV-F6")
def test_the_list_is_in_sku_order_and_filters_by_exact_sku(harness: Harness) -> None:
    """Every record in sku order; `?sku=` the one with that sku exactly; an unknown one
    `[]`.

    Source: capture http/list-200*.txt; Scala `selectAllInventory` (ORDER BY sku).
    """
    base = fresh_sku()
    later = new_stock(harness, 1, f"{base}-b")
    earlier = new_stock(harness, 2, f"{base}-a")
    listed = answered(call(harness, "GET", "/inventorys"), 200, "GET /inventorys").json()
    skus = [s["sku"] for s in listed]
    assert skus == sorted(skus)
    assert skus.index(earlier["sku"]) < skus.index(later["sku"])
    only = answered(call(harness, "GET", f"/inventorys?sku={base}-a"), 200, "GET ?sku")
    assert only.json() == [earlier]
    none = answered(call(harness, "GET", f"/inventorys?sku={base}"), 200, "GET ?sku unknown")
    assert none.json() == []


@pytest.mark.behaviour("INV-F7")
def test_a_reservation_moves_each_lines_quantity_to_reserved(harness: Harness) -> None:
    """201 with the order and its lines as sent; each sku's quantity moves from
    available to reserved; the ledger holds the lines active, numbered from 0.

    Source: capture http/reserve-201.txt, stock-after-reserve.txt, ledger-200-order.txt.
    """
    a = new_stock(harness, 10)["sku"]
    b = new_stock(harness, 3)["sku"]
    order = str(uuid.uuid4())
    lines = (line(a, 4), line(b, 1))
    response = answered(reserve(harness, order, *lines), 201, "reserve")
    assert response.json() == {"orderId": order, "items": list(lines)}
    assert (stock_of(harness, a), stock_of(harness, b)) == ((6, 4), (2, 1))
    rows = ledger(harness, order)
    assert set(rows[0]) == set(captured_json("ledger-200-order")[0]) == LEDGER_FIELDS
    seen = [(r["orderItemId"], r["lineNo"], r["status"], r["releasedAt"]) for r in rows]
    assert seen == [
        (lines[0]["orderItemId"], 0, "active", None),
        (lines[1]["orderItemId"], 1, "active", None),
    ]


@pytest.mark.behaviour("INV-F7")
def test_a_reservation_is_all_or_nothing_listing_every_failed_line(harness: Harness) -> None:
    """Demand summed per sku over what's available, or a sku with no record, is 409
    "Insufficient stock" with every failed line in request order and its reason
    (`insufficient_stock`, `unknown_sku`); nothing is reserved, the ledger stays empty.

    Source: capture http/reserve-409-*.txt, stock-after-rejections.txt; Scala
    `ReserveOrder.failures`.
    """
    a = new_stock(harness, 2)["sku"]
    b = new_stock(harness, 5)["sku"]
    order = str(uuid.uuid4())
    lines = (line(b, 1), line(a, 1), line(f"{a}-nope", 1), line(a, 2))
    response = answered(reserve(harness, order, *lines), 409, "reserve, short")
    want = [
        {"orderItemId": lines[1]["orderItemId"], "sku": a, "reason": "insufficient_stock"},
        {"orderItemId": lines[2]["orderItemId"], "sku": f"{a}-nope", "reason": "unknown_sku"},
        {"orderItemId": lines[3]["orderItemId"], "sku": a, "reason": "insufficient_stock"},
    ]
    assert response.json() == {"error": "Insufficient stock", "failures": want}
    assert (stock_of(harness, a), stock_of(harness, b)) == ((2, 0), (5, 0))
    assert ledger(harness, order) == []


@pytest.mark.behaviour("INV-F8")
def test_a_repeat_answers_the_original_lines_and_a_released_order_is_409(
    harness: Harness,
) -> None:
    """The same orderId again, whatever its lines: 201 with the lines it holds, nothing
    more reserved. Once released: 409 "Order reservation already released or shipped".

    Source: capture http/reserve-201-repeat-other-lines.txt, stock-after-repeat.txt,
    reserve-409-released.txt.
    """
    sku = new_stock(harness, 10)["sku"]
    first = line(sku, 4)
    order = reserved(harness, first)
    again = answered(reserve(harness, order, line(sku, 1)), 201, "reserve again")
    assert again.json() == {"orderId": order, "items": [first]}
    assert stock_of(harness, sku) == (6, 4)
    release(harness, order)
    refused = answered(reserve(harness, order, first), 409, "reserve released")
    assert refused.json() == {"error": "Order reservation already released or shipped"}
    assert stock_of(harness, sku) == (10, 0)


@pytest.mark.parametrize(
    ("order", "items", "reason"),
    [
        pytest.param("nope", "ok", "orderId must be a UUID", id="order-id"),
        pytest.param(None, [], "items must not be empty", id="items-empty"),
        pytest.param(None, "zero", "quantity must be positive", id="quantity-zero"),
        pytest.param(None, "item-id", "orderItemId must be a UUID", id="item-id"),
        pytest.param(None, "duplicate", "duplicate orderItemId", id="duplicate-item"),
    ],
)
@pytest.mark.behaviour("INV-F9")
def test_an_invalid_reservation_is_400_with_its_reason(
    harness: Harness, order: str | None, items: object, reason: str
) -> None:
    """400 with the JSON reason, nothing reserved.

    Source: capture http/reserve-400-*.txt; Scala `ReserveOrder.validate`.
    """
    sku = new_stock(harness, 5)["sku"]
    item = str(uuid.uuid4())
    lines = {
        "ok": [line(sku, 1)],
        "zero": [line(sku, 0)],
        "item-id": [line(sku, 1, "x")],
        "duplicate": [line(sku, 1, item), line(sku, 1, item)],
    }.get(str(items), [])
    body = reserve_body(order or str(uuid.uuid4()), *lines)
    response = call(harness, "POST", RESERVATIONS, body=body, headers=JSON)
    assert answered(response, 400, "reserve, invalid").json() == {"error": reason}
    assert stock_of(harness, sku) == (5, 0)


@pytest.mark.behaviour("INV-F9")
def test_an_undecodable_reservation_body_is_400(harness: Harness) -> None:
    """Malformed JSON is 400.

    Source: capture http/reserve-400-body-malformed.txt.
    """
    response = call(harness, "POST", RESERVATIONS, body=b'{"orderId":', headers=JSON)
    answered(response, 400, "reserve, malformed")


@pytest.mark.behaviour("INV-F10")
def test_release_returns_the_stock_and_is_always_204(harness: Harness) -> None:
    """204: active lines go back to available, the ledger lines released with
    releasedAt; again, for an unknown order or a non-UUID, still 204.

    Source: capture http/release-204*.txt, stock-after-release.txt, ledger-200-released.txt.
    """
    sku = new_stock(harness, 10)["sku"]
    order = reserved(harness, line(sku, 3))
    release(harness, order)
    assert stock_of(harness, sku) == (10, 0)
    [row] = ledger(harness, order)
    assert row["status"] == "released"
    assert row["releasedAt"] is not None
    for again in (order, MISSING, "nope"):
        answered(call(harness, "POST", f"{RESERVATIONS}/{again}/release"), 204, f"release {again}")
    assert stock_of(harness, sku) == (10, 0)


@pytest.mark.behaviour("INV-F11")
def test_the_ledger_filters_by_order_and_status(harness: Harness) -> None:
    """`?orderId` an order's rows in line order; `?status` only rows in that status; a
    status other than active/released/shipped or a non-UUID orderId is 400 with its
    reason.

    Source: capture http/ledger-*.txt; Scala `listReservationsServerEndpoint`.
    """
    sku = new_stock(harness, 10)["sku"]
    kept = reserved(harness, line(sku, 1), line(sku, 2))
    gone = reserved(harness, line(sku, 1))
    release(harness, gone)
    assert [r["lineNo"] for r in ledger(harness, kept)] == [0, 1]
    active = answered(call(harness, "GET", f"{RESERVATIONS}?status=active"), 200, "?status")
    orders = {r["orderId"] for r in active.json()}
    assert kept in orders
    assert gone not in orders
    both = f"{RESERVATIONS}?orderId={gone}&status=released"
    assert [r["orderId"] for r in answered(call(harness, "GET", both), 200, "both").json()] == [
        gone
    ]
    bad = answered(call(harness, "GET", f"{RESERVATIONS}?status=gone"), 400, "?status=gone")
    assert bad.json() == {"error": "status must be active, released or shipped"}
    bad = answered(call(harness, "GET", f"{RESERVATIONS}?orderId=nope"), 400, "?orderId=nope")
    assert bad.json() == {"error": "orderId must be a UUID"}


@pytest.mark.behaviour("INV-F15")
def test_reconciliations_filter_by_status_and_order(harness: Harness) -> None:
    """`?status=` other than open/resolved is 400 with the capture's reason; a non-UUID
    `?orderId=` is `[]`.

    Source: capture http/recon-400-status.txt, recon-200-order-not-uuid.txt.
    """
    answered(call(harness, "GET", "/reconciliations?status=open"), 200, "?status=open")
    bad = answered(call(harness, "GET", "/reconciliations?status=closed"), 400, "?status=closed")
    assert bad.json() == captured_json("recon-400-status")
    none = answered(call(harness, "GET", "/reconciliations?orderId=nope"), 200, "?orderId=nope")
    assert none.json() == []


@pytest.mark.behaviour("INV-F17")
def test_readiness_follows_postgres(harness: Harness) -> None:
    """Ready while Postgres is; Postgres down, not ready within the probe and a read is
    500; liveness stays.

    Source: Scala HealthRoutes; capture http/health-ready*.txt, get-500-postgres-down.txt.
    """
    new_stock(harness, 0)
    ready = probe(harness, "/health/ready", PROBE_TIMEOUT_S)
    assert ready == 200, f"ready: answered {ready}, expected 200"
    harness.postgres.stop()
    try:
        ready = probe(harness, "/health/ready", PROBE_TIMEOUT_S)
        assert ready != 200, f"ready, Postgres down: answered {ready}, expected 503 or nothing"
        answered(call(harness, "GET", "/health"), 200, "health, Postgres down")
        read = probe(harness, f"/inventorys/{MISSING}", 20.0)
        assert read == 500, f"GET, Postgres down: answered {read}, expected 500"
    finally:
        harness.postgres.start()


@pytest.mark.behaviour("INV-F18")
def test_gshops_origin_may_call_it_from_the_browser(harness: Harness) -> None:
    """The preflight allows PATCH with Content-Type and Authorization for any origin; a
    list answered to an origin allows it.

    Source: capture http/cors-preflight.txt, cors-simple.txt.
    """
    headers = ORIGIN | {
        "Access-Control-Request-Method": "PATCH",
        "Access-Control-Request-Headers": "Content-Type, Authorization",
    }
    preflight = call(harness, "OPTIONS", "/inventorys", headers=headers)
    answered(preflight, 200, "OPTIONS /inventorys")
    assert str(preflight.header("Access-Control-Allow-Origin")) == "*"
    assert "PATCH" in str(preflight.header("Access-Control-Allow-Methods"))
    allowed = str(preflight.header("Access-Control-Allow-Headers")).lower()
    assert "content-type" in allowed
    assert "authorization" in allowed
    listed = answered(call(harness, "GET", "/inventorys", headers=ORIGIN), 200, "GET with Origin")
    assert str(listed.header("Access-Control-Allow-Origin")) == "*"

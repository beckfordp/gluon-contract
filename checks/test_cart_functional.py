# SPDX-License-Identifier: MIT

"""cart-service, functional (gluon all-Rust Stage A, cart): what gshop's cart and
checkout screens (`frontends/gshop/src/services/cartClient.ts`), the us-02 and us-14
scenarios and the cluster's readiness probe rely on — statuses, items and the error
reasons — not the bytes.

Expectations come from the reference: the capture `contracts/cart-service/20261122`
(`http/*.txt`, `redis-*.txt`, taken by its `capture.sh`) and the Scala service's
`CartRoutes`/`CartStore`. Never from the implementation under test.
"""

import json

import pytest
from cart_support import (
    MISSING,
    ORIGIN,
    add,
    answered,
    call,
    captured_json,
    new_cart,
)
from support import JSON

from gluon_contract.harness import Harness


def probe(harness: Harness, path: str, timeout_s: float) -> int | None:
    """GET `path`'s status, or None when nothing answers within `timeout_s`."""
    try:
        return call(harness, "GET", path, timeout_s=timeout_s).status
    except OSError:
        return None


pytestmark = pytest.mark.service("cart-service")
"""cart-service's contract: deselected in a run for another service (RPN-3)."""

PROBE_TIMEOUT_S = 1.0
"""kubelet's default readiness timeout (the gluon chart sets none)."""

TTL_S = 86_400
"""`redis.ttl-seconds`, 24 h (application.conf; capture redis-ttl.txt)."""


@pytest.mark.behaviour("CART-F1")
def test_creating_a_cart_answers_a_new_empty_one(harness: Harness) -> None:
    """201 with an id, no items and createdAt = updatedAt; every call a new cart.

    Source: capture http/create-201.txt; CartRoutes "Not idempotent: each call is a new cart".
    """
    first, second = new_cart(harness), new_cart(harness)
    assert first["items"] == captured_json("create-201")["items"] == {}
    assert first["createdAt"] == first["updatedAt"]
    assert first["id"] != second["id"]


@pytest.mark.behaviour("CART-F2")
def test_a_cart_reads_back_and_a_missing_one_is_404(harness: Harness) -> None:
    """GET answers the cart as created; an id no cart has is 404 "Cart not found"; a
    malformed id is 400.

    Source: capture http/get-200-empty.txt, get-404.txt, get-400-malformed-id.txt.
    """
    cart = new_cart(harness)
    read = answered(call(harness, "GET", f"/carts/{cart['id']}"), 200, "GET /carts/{id}").json()
    assert read == cart
    missing = answered(call(harness, "GET", f"/carts/{MISSING}"), 404, "GET /carts/{missing}")
    assert missing.json() == captured_json("get-404") == {"error": "Cart not found"}
    answered(call(harness, "GET", "/carts/not-a-uuid"), 400, "GET /carts/not-a-uuid")


@pytest.mark.behaviour("CART-F3")
def test_adding_puts_a_line_in_the_cart_and_adding_again_increments_it(harness: Harness) -> None:
    """Each add answers the whole cart: a new sku's line, then the same sku incremented;
    updatedAt moves, createdAt stays.

    Source: capture http/add-200*.txt, get-200-items.txt (2 + 3 → 5, then a second sku).
    """
    cart = new_cart(harness)
    added = answered(add(harness, cart["id"], "SKU-MUG-001", 2), 200, "POST items").json()
    assert added["items"] == captured_json("add-200")["items"] == {"SKU-MUG-001": 2}
    answered(add(harness, cart["id"], "SKU-MUG-001", 3), 200, "POST items again")
    last = answered(add(harness, cart["id"], "SKU-TEE-002", 1), 200, "POST a second sku").json()
    assert last["items"] == captured_json("get-200-items")["items"]
    assert last["createdAt"] == cart["createdAt"]
    assert last["updatedAt"] >= cart["updatedAt"]
    read = answered(call(harness, "GET", f"/carts/{cart['id']}"), 200, "GET after adds").json()
    assert read["items"] == last["items"]


@pytest.mark.behaviour("CART-F4")
@pytest.mark.parametrize(
    ("sku", "quantity", "captured"),
    [
        pytest.param("SKU-MUG-001", 995, "add-400-over-limit", id="add-400-over-limit"),
        pytest.param("SKU-MUG-001", 0, "add-400-quantity-zero", id="add-400-quantity-zero"),
        pytest.param("SKU-MUG-001", 1000, "add-400-quantity-1000", id="add-400-quantity-1000"),
        pytest.param("  ", 1, "add-400-sku-blank", id="add-400-sku-blank"),
        pytest.param("__created_at", 1, "add-400-sku-reserved", id="add-400-sku-reserved"),
        pytest.param("S" * 129, 1, "add-400-sku-long", id="add-400-sku-long"),
    ],
)
def test_an_add_outside_the_limits_is_refused_and_changes_nothing(
    harness: Harness, sku: str, quantity: int, captured: str
) -> None:
    """400 with the capture's reason ("Invalid quantity": outside 1..999 or a line past
    999; "Invalid sku": blank, over 128 characters, or the reserved `__` prefix); the
    cart is unchanged.

    Source: capture http/add-400-*.txt; CartRoutes addItemEndpoint.
    """
    cart = new_cart(harness)
    answered(add(harness, cart["id"], "SKU-MUG-001", 5), 200, "POST items")
    refused = answered(add(harness, cart["id"], sku, quantity), 400, f"POST {captured}")
    assert refused.json() == captured_json(captured)
    after = answered(call(harness, "GET", f"/carts/{cart['id']}"), 200, "GET after").json()
    assert after["items"] == {"SKU-MUG-001": 5}


@pytest.mark.behaviour("CART-F4")
def test_the_body_is_judged_before_the_cart_is_looked_up(harness: Harness) -> None:
    """An invalid line for a cart that doesn't exist is 400, a valid one 404; an
    undecodable body is 400.

    Source: capture http/add-400-invalid-before-lookup.txt, add-404.txt,
    add-400-body-malformed.txt.
    """
    invalid = answered(add(harness, MISSING, "SKU-MUG-001", 0), 400, "invalid add, no cart")
    assert invalid.json() == captured_json("add-400-invalid-before-lookup")
    missing = answered(add(harness, MISSING, "SKU-MUG-001", 1), 404, "valid add, no cart")
    assert missing.json() == captured_json("add-404")
    cart = new_cart(harness)
    path = f"/carts/{cart['id']}/items"
    answered(call(harness, "POST", path, body=b'{"sku":', headers=JSON), 400, "malformed body")


@pytest.mark.behaviour("CART-F5")
def test_removing_drops_the_line_whatever_its_quantity(harness: Harness) -> None:
    """DELETE …/items/{sku} answers the cart without that line; a sku not in the cart
    answers it unchanged; a reserved sku is 400; a missing cart 404.

    Source: capture http/remove-200*.txt, remove-400-sku-reserved.txt, remove-404.txt.
    """
    cart = new_cart(harness)
    answered(add(harness, cart["id"], "SKU-MUG-001", 5), 200, "POST items")
    answered(add(harness, cart["id"], "SKU-TEE-002", 1), 200, "POST items")
    base = f"/carts/{cart['id']}/items"
    removed = answered(call(harness, "DELETE", f"{base}/SKU-TEE-002"), 200, "DELETE item").json()
    assert removed["items"] == captured_json("remove-200")["items"] == {"SKU-MUG-001": 5}
    same = answered(call(harness, "DELETE", f"{base}/SKU-NOPE"), 200, "DELETE absent").json()
    assert same["items"] == {"SKU-MUG-001": 5}
    answered(call(harness, "DELETE", f"{base}/__updated_at"), 400, "DELETE reserved sku")
    gone = call(harness, "DELETE", f"/carts/{MISSING}/items/SKU-MUG-001")
    assert answered(gone, 404, "DELETE item, no cart").json() == captured_json("remove-404")


@pytest.mark.behaviour("CART-F6")
def test_deleting_a_cart_is_204_then_it_is_gone(harness: Harness) -> None:
    """204; then GET and a second DELETE are 404.

    Source: capture http/delete-204.txt, delete-404.txt, get-404-deleted.txt.
    """
    cart = new_cart(harness)
    path = f"/carts/{cart['id']}"
    answered(call(harness, "DELETE", path), 204, "DELETE /carts/{id}")
    answered(call(harness, "GET", path), 404, "GET deleted")
    answered(call(harness, "DELETE", path), 404, "DELETE again")


@pytest.mark.behaviour("CART-F7")
def test_a_cart_expires_a_day_after_its_last_write(harness: Harness) -> None:
    """Created with a 24 h TTL, and every write starts it again (an abandoned cart goes;
    an active one stays).

    Source: capture redis-ttl.txt (86400); CartRoutes ("a 24h TTL (refreshed by every
    write)"); CartStore mutationScript (EXPIRE on every write).
    """
    assert harness.redis is not None
    cart = new_cart(harness)
    key = f"cart:{cart['id']}"
    assert TTL_S - 60 <= int(harness.redis.command("TTL", key)) <= TTL_S
    harness.redis.command("EXPIRE", key, "100")
    answered(add(harness, cart["id"], "SKU-MUG-001", 1), 200, "POST items")
    assert TTL_S - 60 <= int(harness.redis.command("TTL", key)) <= TTL_S


@pytest.mark.behaviour("CART-F8")
def test_gshops_origin_may_call_it_from_the_browser(harness: Harness) -> None:
    """A cross-origin answer allows any origin; a preflight for POST with a JSON body is
    allowed, as are GET and DELETE.

    Source: capture http/cors-simple.txt, cors-preflight.txt; Cors.scala.
    """
    simple = answered(call(harness, "POST", "/carts", headers=ORIGIN), 201, "POST with Origin")
    assert simple.header("Access-Control-Allow-Origin") == "*"
    preflight = call(
        harness,
        "OPTIONS",
        "/carts",
        headers={
            **ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type",
        },
    )
    answered(preflight, 200, "OPTIONS /carts")
    methods = {m.strip().upper() for m in preflight.header_set("Access-Control-Allow-Methods")}
    assert {"GET", "POST", "DELETE"} <= methods, methods
    allowed = {h.strip().lower() for h in preflight.header_set("Access-Control-Allow-Headers")}
    assert "content-type" in allowed, allowed


@pytest.mark.behaviour("CART-F9")
def test_readiness_follows_redis_and_a_cart_is_never_read_as_missing(harness: Harness) -> None:
    """/health is 200 throughout; while Redis is down /health/ready isn't 200 within the
    probe's timeout (kubelet's default 1 s: 503, or no answer) and is 200 when it is
    back; a cart read while it is down is never 200 or 404 (an error, or no answer).

    Source: capture http/health*.txt; HealthRoutes ("200 when Redis answers a ping, else
    503"). With Redis refusing connections the Scala service doesn't answer at all (its
    client queues commands until it reconnects; the capture's 503/500 came through
    Docker's port proxy): all-Rust decision A7.
    """
    assert harness.redis is not None
    answered(call(harness, "GET", "/health/ready"), 200, "ready")
    harness.redis.stop()
    try:
        ready = probe(harness, "/health/ready", PROBE_TIMEOUT_S)
        assert ready != 200, f"ready, Redis down: answered {ready}, expected 503 or nothing"
        answered(call(harness, "GET", "/health"), 200, "health, Redis down")
        read = probe(harness, f"/carts/{MISSING}", 20.0)
        assert read not in {200, 404}, f"GET, Redis down: answered {read}, expected an error"
    finally:
        harness.redis.start_again()
    answered(call(harness, "GET", "/health/ready"), 200, "ready, Redis back")
    new_cart(harness)


@pytest.mark.behaviour("CART-F10")
def test_a_cart_the_scala_service_stored_is_read_as_it_stored_it(harness: Harness) -> None:
    """A switch keeps the carts in Redis: a cart in the Scala service's form (hash
    `cart:<id>`, `__created_at`/`__updated_at` instants, sku → quantity) reads back.

    Source: capture redis-keys.txt, redis-hash.txt; CartStore keyFor/parseCart.
    """
    assert harness.redis is not None
    cart = "3f2b8c1e-7a4d-4e9b-9c2a-1d5e6f7a8b90"
    created, updated = "2026-11-22T20:29:06.704453Z", "2026-11-22T20:30:01.123456Z"
    harness.redis.command(
        "HSET",
        f"cart:{cart}",
        "__created_at",
        created,
        "__updated_at",
        updated,
        "SKU-MUG-001",
        "2",
    )
    harness.redis.command("EXPIRE", f"cart:{cart}", "600")
    read = answered(call(harness, "GET", f"/carts/{cart}"), 200, "GET a Scala-stored cart")
    body = read.json()
    assert body["id"] == cart
    assert body["items"] == {"SKU-MUG-001": 2}
    assert (body["createdAt"], body["updatedAt"]) == (created, updated)
    added = answered(add(harness, cart, "SKU-MUG-001", 1), 200, "POST to a Scala-stored cart")
    assert json.loads(added.body)["items"] == {"SKU-MUG-001": 3}

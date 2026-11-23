# SPDX-License-Identifier: MIT

"""What the harness starts for each service besides Postgres and the OTLP stub (RPN-3 FR2).

Sources: each service's `application.conf` (`${?VAR}` overrides) and gluon
`environments/local/<service>.values.yaml`; for notification-service's topics, the
capture's `CAPTURE.sh`.
"""

import json
from pathlib import Path

import pytest

from gluon_contract import services
from gluon_contract.config import load_config
from gluon_contract.env_contract import Endpoints, service_env
from gluon_contract.notification_scenarios import TOPICS
from gluon_contract.services import (
    KNOWN_SERVICES,
    PROFILES,
    ServiceProfile,
    UnknownServiceError,
    profile,
    stub_answer,
    stub_writes,
    variable_prefix,
)


def test_user_service_needs_nothing_beyond_postgres_and_otlp() -> None:
    """user-service reads no broker and calls no service (its outbox reaches Kafka by CDC)."""
    user = profile("user-service")
    assert (user.kafka, user.topics, user.calls) == (False, (), ())
    assert profile("user-service").kafka is False


def test_notification_service_needs_a_broker_with_its_four_input_topics() -> None:
    """KAFKA_BOOTSTRAP_SERVERS; the topics CAPTURE.sh creates before the service starts."""
    notification = profile("notification-service")
    assert notification.kafka is True
    assert notification.topics == (
        "user-events",
        "order-events",
        "payment-events",
        "fulfilment-events",
    )
    assert notification.topics == TOPICS


def test_notification_service_calls_user_service_and_order_service() -> None:
    """USER_SERVICE_URL and ORDER_SERVICE_URL (recipient resolution, ADR 0025)."""
    assert profile("notification-service").calls == ("user-service", "order-service")


def test_the_known_services_are_the_profiled_ones() -> None:
    """In the order the ports began; a run names one (there is no default)."""
    assert KNOWN_SERVICES == (
        "user-service",
        "notification-service",
        "cart-service",
        "catalog-service",
        "inventory-service",
        "payment-service",
        "order-service",
        "fulfilment-service",
    )


def test_a_service_without_a_profile_is_an_error_naming_the_known_ones() -> None:
    """shipping-service follows the naming, but the harness can't start it."""
    with pytest.raises(UnknownServiceError, match="shipping-service") as raised:
        profile("shipping-service")
    assert "user-service, notification-service, cart-service" in str(raised.value)


def test_topics_need_a_broker() -> None:
    """Every profile that consumes topics gets a broker to create them on."""
    assert all(known.kafka for known in PROFILES if known.topics)


def test_a_stub_for_user_service_answers_a_user_lookup() -> None:
    """Its profile's stub answer: `GET /users/{id}` as the capture's users-200 shape."""
    answer = stub_answer("user-service")
    body = answer("/users/abc")
    assert body is not None
    assert json.loads(body) == {
        "userId": "abc",
        "email": "abc@example.com",
        "createdAt": "2026-11-09T18:43:19.511602Z",
    }
    assert answer("/users/abc/orders") is None


def test_a_stub_for_order_service_finds_no_order_it_isnt_told_of() -> None:
    """notification-service's stub for order-service finds no order unless the id is one
    fulfilment-service's checks mark (all-Rust Stage A, fulfilment)."""
    assert stub_answer("order-service")("/orders/1") is None
    assert stub_answer("order-service")("/orders/3f2b8c1e-7a4d-4e9b-9c2a-1d5e6f7a8b90") is None


def test_a_new_service_is_one_profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Adding a service (basket-service, say) is its profile plus its checks (gluon TD-44):
    the harness finds its capture, names its variables, configures a run for it, and
    stubs it for a caller, with nothing else edited."""
    basket = ServiceProfile(name="basket-service", calls=("user-service",), stub=lambda _: b"{}")
    monkeypatch.setattr(services, "PROFILES", (*services.PROFILES, basket))
    capture = tmp_path / "basket-service" / "20261120"
    capture.mkdir(parents=True)
    (capture / "PROVENANCE.md").write_text("laptop\n", encoding="utf-8")

    assert profile("basket-service").capture(tmp_path) == capture
    assert variable_prefix("basket-service") == "BASKET_SERVICE"
    endpoints = Endpoints(
        http_port=1,
        metrics_port=2,
        postgres_host="127.0.0.1",
        postgres_port=3,
        otlp_endpoint="http://127.0.0.1:4",
        service_urls={"user-service": "http://stub"},
    )
    env = service_env("basket-service", endpoints, base_env={})
    assert (env["BASKET_SERVICE_PORT"], env["POSTGRES_DB"], env["USER_SERVICE_URL"]) == (
        "1",
        "basket",
        "http://stub",
    )
    assert stub_answer("basket-service")("/carts/1") == b"{}"
    pg_bin = tmp_path / "pg"
    pg_bin.mkdir()
    for tool in ("initdb", "pg_ctl", "createdb"):
        (pg_bin / tool).write_text("#!/bin/sh\n", encoding="utf-8")
        (pg_bin / tool).chmod(0o755)
    config = load_config(
        {"CONTRACT_TARGET_CMD": "basket", "CONTRACT_SERVICE": "basket-service"},
        cwd=tmp_path,
        which=lambda name: str(pg_bin / name),
    )
    assert config.service == "basket-service"


def test_a_profile_says_how_its_stub_answers_writes(monkeypatch: pytest.MonkeyPatch) -> None:
    """A service the harness stubs answers writes as its profile says (all-Rust Stage A
    P0.3); without a profile, or by default, none."""
    assert stub_writes("user-service")("POST", "/users", b"{}") is None
    assert stub_writes("shipping-service")("POST", "/shipments", b"{}") is None
    answered = (201, b"{}")
    shipping = services.ServiceProfile(name="shipping-service", writes=lambda m, p, b: answered)
    monkeypatch.setattr(services, "PROFILES", (*services.PROFILES, shipping))
    assert stub_writes("shipping-service")("POST", "/shipments", b"{}") == answered


def test_order_service_needs_postgres_redis_a_broker_and_two_callees() -> None:
    """application.conf: postgres, redis (order history), kafka (payment-events and
    fulfilment-events), inventory-client and payment-client (all-Rust Stage A, order)."""
    order = profile("order-service")
    assert (order.postgres, order.redis, order.kafka) == (True, True, True)
    assert order.topics == ("payment-events", "fulfilment-events")
    assert order.calls == ("inventory-service", "payment-service")


def test_a_stub_for_inventory_service_reserves_unless_a_sku_is_out_of_stock() -> None:
    """201 echoing the request (capture contracts/inventory-service http/reserve-201.txt);
    lines whose SKU starts with `SKU-OUT` fail `insufficient_stock` (reserve-409-*.txt); a
    release is 204."""
    writes = stub_writes("inventory-service")
    lines = [
        {"orderItemId": "i1", "sku": "SKU-A", "quantity": 1},
        {"orderItemId": "i2", "sku": "SKU-OUT-1", "quantity": 2},
    ]
    request = {"orderId": "o1", "items": lines[:1]}
    reserved = writes("POST", "/inventorys/order-reservations", json.dumps(request).encode())
    assert reserved is not None
    assert (reserved[0], json.loads(reserved[1])) == (201, request)
    rejected = writes(
        "POST",
        "/inventorys/order-reservations",
        json.dumps({"orderId": "o1", "items": lines}).encode(),
    )
    assert rejected is not None
    assert (rejected[0], json.loads(rejected[1])) == (
        409,
        {
            "error": "Insufficient stock",
            "failures": [{"orderItemId": "i2", "sku": "SKU-OUT-1", "reason": "insufficient_stock"}],
        },
    )
    assert writes("POST", "/inventorys/order-reservations/o1/release", b"") == (204, b"")
    assert writes("POST", "/inventorys/stock", b"{}") is None


def test_a_stub_for_payment_service_authorizes_unless_the_method_declines_or_is_unknown() -> None:
    """200 {authId, expiresAt} (capture contracts/payment-service http/authorize-200.txt);
    services.DECLINING_METHOD 402 {error, reason} (authorize-402-declined.txt);
    services.UNKNOWN_METHOD 404 (authorize-404-method.txt)."""
    writes = stub_writes("payment-service")

    def authorize(method: str) -> tuple[int, dict[str, object]]:
        body = {"orderId": "o1", "amountCents": 100, "paymentMethodId": method}
        answer = writes("POST", "/payments/authorize", json.dumps(body).encode())
        assert answer is not None
        return answer[0], json.loads(answer[1])

    status, approved = authorize("9b2e4c7a-1f3d-4a6b-8c5e-2d7f0a1b3c4e")
    assert status == 200
    assert set(approved) == {"authId", "expiresAt"}
    assert str(approved["authId"]).startswith("auth_")
    assert authorize(services.DECLINING_METHOD) == (
        402,
        {"error": "Payment declined", "reason": "insufficient_funds"},
    )
    assert authorize(services.UNKNOWN_METHOD) == (404, {"error": "Payment method not found"})
    assert writes("POST", "/payments", b"{}") is None


def test_fulfilment_service_needs_postgres_a_broker_and_order_service() -> None:
    """application.conf: postgres, kafka (payment-events and order-events), order-client;
    the simulation route on, as gluon-local's values file sets it (all-Rust Stage A,
    fulfilment)."""
    fulfilment = profile("fulfilment-service")
    assert (fulfilment.postgres, fulfilment.redis, fulfilment.kafka) == (True, False, True)
    assert fulfilment.topics == ("payment-events", "order-events")
    assert fulfilment.calls == ("order-service",)
    assert fulfilment.settings == (("FULFILMENT_SIMULATION_ENABLED", "true"),)


def test_a_stub_for_order_service_answers_a_marked_order_as_order_service_does() -> None:
    """An id starting services.ORDER_FOUND is an order with two lines and a shipping
    address (capture contracts/order-service/20261123 http/get-200.txt's shape); one
    starting services.ORDER_NO_ADDRESS has none; any other 404."""
    answer = stub_answer("order-service")
    found_id = f"{services.ORDER_FOUND}-0000-4000-8000-000000000001"
    found = answer(f"/orders/{found_id}")
    assert found is not None
    order = json.loads(found)
    assert order["id"] == found_id
    assert [(i["sku"], i["quantity"], i["unitPriceCents"]) for i in order["items"]] == [
        ("SKU-FUL-001", 2, 1250),
        ("SKU-FUL-002", 1, 500),
    ]
    assert order["items"][0]["productName"] == "Fulfilment Mug"
    assert order["shippingAddress"] == {
        "line1": "1 High Street",
        "line2": "Flat 2",
        "city": "London",
        "postalCode": "SW1A 1AA",
        "country": "GB",
    }
    bare = answer(f"/orders/{services.ORDER_NO_ADDRESS}-0000-4000-8000-000000000001")
    assert bare is not None
    assert json.loads(bare)["shippingAddress"] is None
    assert answer(f"/orders/{found_id}/items") is None

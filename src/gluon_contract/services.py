# SPDX-License-Identifier: MIT

"""Each service as the harness knows it (RPN-3, gluon TD-44): its capture, and what the
harness starts for it besides Postgres and the OTLP stub.

A service's profile names its dependencies as gluon-local gives them: a Kafka
broker (and the topics it consumes, created before it starts), and the services
it calls over HTTP. The harness starts a broker and a stub for each; the env
contract (`env_contract.py`) points the service at them.

Sources: each service's `src/main/resources/application.conf` (the `${?VAR}`
overrides) and gluon `environments/local/<service>.values.yaml`; for
notification-service's topics, the capture's `CAPTURE.sh`
(`contracts/notification-service/20261111/`).
"""

import json
import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from gluon_contract.contracts import CONTRACTS_ROOT, latest_capture
from gluon_contract.http_stub import Answer, WriteAnswer, no_answer, no_write


class UnknownServiceError(Exception):
    """The harness has no profile for the service, so it can't start it."""


@dataclass(frozen=True, slots=True)
class ServiceProfile:
    """One service's dependencies beyond Postgres and the OTLP stub."""

    name: str
    kafka: bool = False
    """Reads `KAFKA_BOOTSTRAP_SERVERS`: the harness starts a broker."""
    redis: bool = False
    """Reads `REDIS_URI`: the harness starts a throwaway Redis (all-Rust Stage A)."""
    postgres: bool = True
    """Reads `POSTGRES_*` (every service but cart-service, whose store is Redis)."""
    topics: tuple[str, ...] = ()
    """The topics it consumes, created on that broker before it starts."""
    calls: tuple[str, ...] = ()
    """The services it calls: each is stubbed, its `<prefix>_URL` pointing there."""
    prefix: str | None = None
    """Its variables' prefix (`<prefix>_PORT`, `<prefix>_URL`), if not `<DOMAIN>_SERVICE`."""
    stub: Answer = no_answer
    """How a stub standing in for it answers GETs, for a service that calls it."""
    writes: WriteAnswer = no_write
    """How that stub answers POSTs, PUTs, PATCHes and DELETEs (all-Rust Stage A P0.3)."""
    settings: tuple[tuple[str, str], ...] = ()
    """Fixed variables gluon-local's values file sets beyond the addresses, as (name, value)
    (all-Rust Stage A, payment)."""

    def capture(self, root: Path = CONTRACTS_ROOT) -> Path:
        """What the Scala service was captured doing: its newest `contracts/<name>/<date>/`.

        Raises:
            ContractsError: if there is none yet, or one lacks its provenance.
        """
        return latest_capture(root, self.name)


USER_PATH = re.compile(r"^/users/([^/?]+)$")


def user_lookup(path: str) -> bytes | None:
    """user-service's `GET /users/{id}` for an existing user (capture http/users-200.txt's
    shape); None for any other path."""
    match = USER_PATH.match(path)
    if match is None:
        return None
    user_id = match.group(1)
    return json.dumps(
        {
            "userId": user_id,
            "email": f"{user_id}@example.com",
            "createdAt": "2026-11-09T18:43:19.511602Z",
        },
        separators=(",", ":"),
    ).encode()


ORDER_PATH = re.compile(r"^/orders/([^/?]+)$")
ORDER_FOUND = "f1f1f1f1"
"""An order id starting with this is one order-service's stub finds (fulfilment's checks)."""
ORDER_NO_ADDRESS = "f2f2f2f2"
"""An order id starting with this is one it finds without a shipping address."""


def order_lookup(path: str) -> bytes | None:
    """order-service's `GET /orders/{id}` (capture contracts/order-service/20261123
    http/get-200.txt's shape) for an id starting ORDER_FOUND, two lines and a shipping
    address; ORDER_NO_ADDRESS, the address null; None for any other path or id (a 404:
    notification-service's checks find no order)."""
    match = ORDER_PATH.match(path)
    if match is None or not match.group(1).startswith((ORDER_FOUND, ORDER_NO_ADDRESS)):
        return None
    order_id = match.group(1)
    address = None
    if order_id.startswith(ORDER_FOUND):
        address = {
            "line1": "1 High Street",
            "line2": "Flat 2",
            "city": "London",
            "postalCode": "SW1A 1AA",
            "country": "GB",
        }
    item = "00000000-0000-4000-8000-0000000000"
    return json.dumps(
        {
            "id": order_id,
            "customerId": "7d1e4b2a-9c3f-4e8a-b5d6-1f2a3b4c5d6e",
            "totalCents": 3000,
            "status": "authorized",
            "items": [
                {
                    "id": f"{item}01",
                    "sku": "SKU-FUL-001",
                    "productName": "Fulfilment Mug",
                    "unitPriceCents": 1250,
                    "quantity": 2,
                },
                {
                    "id": f"{item}02",
                    "sku": "SKU-FUL-002",
                    "productName": "Fulfilment Cup",
                    "unitPriceCents": 500,
                    "quantity": 1,
                },
            ],
            "createdAt": "2026-11-23T10:00:00.000000Z",
            "updatedAt": "2026-11-23T10:00:00.000000Z",
            "shippingAddress": address,
            "guestEmail": None,
        },
        separators=(",", ":"),
    ).encode()


OUT_OF_STOCK = "SKU-OUT"
"""A line whose SKU starts with this is one inventory-service's stub can't reserve."""
DECLINING_METHOD = "00000000-0000-4000-8000-00000000d402"
"""A payment method payment-service's stub declines (`insufficient_funds`)."""
UNKNOWN_METHOD = "00000000-0000-4000-8000-000000000404"
"""A payment method payment-service's stub doesn't know."""
RESERVATIONS = "/inventorys/order-reservations"
RELEASE_PATH = re.compile(r"^/inventorys/order-reservations/[^/?]+/release$")


def _json(status: int, body: object) -> tuple[int, bytes]:
    return status, json.dumps(body, separators=(",", ":")).encode()


def inventory_writes(method: str, path: str, body: bytes) -> tuple[int, bytes] | None:
    """inventory-service's order reservations as order-service calls them: a reserve is 201
    echoing the request (capture contracts/inventory-service http/reserve-201.txt) unless a
    line's SKU starts with OUT_OF_STOCK, then 409 with those lines' failures
    (reserve-409-insufficient.txt); a release is 204 (release-204.txt); else None."""
    if method != "POST":
        return None
    if RELEASE_PATH.match(path):
        return 204, b""
    if path != RESERVATIONS:
        return None
    request = json.loads(body)
    failures = [
        {"orderItemId": line["orderItemId"], "sku": line["sku"], "reason": "insufficient_stock"}
        for line in request.get("items", [])
        if str(line.get("sku", "")).startswith(OUT_OF_STOCK)
    ]
    if failures:
        return _json(409, {"error": "Insufficient stock", "failures": failures})
    return _json(201, request)


def payment_writes(method: str, path: str, body: bytes) -> tuple[int, bytes] | None:
    """payment-service's authorize as order-service calls it: 200 {authId, expiresAt seven
    days on} (capture contracts/payment-service http/authorize-200.txt); DECLINING_METHOD
    402 (authorize-402-declined.txt); UNKNOWN_METHOD 404 (authorize-404-method.txt);
    else None."""
    if (method, path) != ("POST", "/payments/authorize"):
        return None
    chosen = json.loads(body).get("paymentMethodId")
    if chosen == DECLINING_METHOD:
        return _json(402, {"error": "Payment declined", "reason": "insufficient_funds"})
    if chosen == UNKNOWN_METHOD:
        return _json(404, {"error": "Payment method not found"})
    expires = (datetime.now(UTC) + timedelta(days=7)).isoformat().replace("+00:00", "Z")
    return _json(200, {"authId": f"auth_{uuid.uuid4()}", "expiresAt": expires})


PROFILES = (
    # Its outbox reaches Kafka through Debezium (the CDC group's stack), not a client.
    # Called by notification-service (recipient lookup) and the consumer probe.
    ServiceProfile(name="user-service", stub=user_lookup),
    # application.conf: kafka.bootstrap-servers, user-client, order-client (ADR 0025).
    ServiceProfile(
        name="notification-service",
        kafka=True,
        topics=("user-events", "order-events", "payment-events", "fulfilment-events"),
        calls=("user-service", "order-service"),
    ),
    # Its carts live in Redis only (no Postgres: the POSTGRES_* it is given go unread);
    # called by gshop alone (all-Rust Stage A, cart).
    ServiceProfile(name="cart-service", redis=True, postgres=False),
    # Postgres is its store; Redis caches the list pages (US-1.2). No Kafka, no calls
    # (all-Rust Stage A, catalog).
    ServiceProfile(name="catalog-service", redis=True),
    # Postgres is its store; it consumes OrderCancelled and DispatchConfirmed and
    # dead-letters to `<topic>-dlq`. Called by order-service, gshop and the admin screens;
    # calls nothing (all-Rust Stage A, inventory).
    ServiceProfile(
        name="inventory-service",
        kafka=True,
        topics=("order-events", "fulfilment-events"),
        writes=inventory_writes,
    ),
    # Postgres is its store and its outbox (`payment-events`, through Debezium); it
    # consumes OrderCancelled, DispatchConfirmed and DispatchFailed and dead-letters to
    # `<topic>-dlq`. Called by order-service and gshop; calls nothing (its gateway is
    # simulated in-process; all-Rust Stage A, payment).
    ServiceProfile(
        name="payment-service",
        kafka=True,
        topics=("order-events", "fulfilment-events"),
        settings=(("PAYMENT_EXPIRY_SWEEP_INTERVAL", "5s"),),
        writes=payment_writes,
    ),
    # Postgres is its store and its outbox (`order-events`, through Debezium); Redis caches
    # each customer's history (US-8.1). It consumes `payment-events` and
    # `fulfilment-events` and dead-letters to `<topic>-dlq`; it calls inventory-service
    # (reserve, release) and payment-service (authorize) at checkout (all-Rust Stage A,
    # order).
    ServiceProfile(
        name="order-service",
        kafka=True,
        redis=True,
        topics=("payment-events", "fulfilment-events"),
        calls=("inventory-service", "payment-service"),
        stub=order_lookup,
    ),
    # Postgres is its store and its outbox (`fulfilment-events`, through Debezium); it
    # consumes PaymentAuthorized (`payment-events`, looking the order up with
    # order-service) and OrderCancelled (`order-events`), dead-lettering to `<topic>-dlq`;
    # the simulation route is on, as gluon-local sets it (all-Rust Stage A, fulfilment).
    ServiceProfile(
        name="fulfilment-service",
        kafka=True,
        topics=("payment-events", "order-events"),
        calls=("order-service",),
        settings=(("FULFILMENT_SIMULATION_ENABLED", "true"),),
    ),
)

KNOWN_SERVICES = tuple(known.name for known in PROFILES)
"""The services a run can judge, one named per run (no default: gluon TD-44)."""


def profile(service: str) -> ServiceProfile:
    """The profile of `service`.

    Raises:
        UnknownServiceError: naming the services the harness knows.
    """
    known = _known(service)
    if known is not None:
        return known
    raise UnknownServiceError(
        f"the harness has no profile for {service!r} (it knows {', '.join(KNOWN_SERVICES)}); "
        "add one to gluon_contract/services.py"
    )


def domain_of(service: str) -> str:
    """`user-service` → `user`."""
    return service.removesuffix("-service")


def variable_prefix(service: str) -> str:
    """Its profile's prefix, else `notification-service` → `NOTIFICATION_SERVICE`; a
    service the harness only stubs has no profile and the derived prefix."""
    known = _known(service)
    own = None if known is None else known.prefix
    return own or domain_of(service).upper().replace("-", "_") + "_SERVICE"


def stub_answer(service: str) -> Answer:
    """How a stub for `service` answers: its profile's; a service the harness only stubs
    (no profile) finds nothing until a check scripts it."""
    known = _known(service)
    return no_answer if known is None else known.stub


def stub_writes(service: str) -> WriteAnswer:
    """How a stub for `service` answers writes: its profile's; none without a profile."""
    known = _known(service)
    return no_write if known is None else known.writes


def _known(service: str) -> ServiceProfile | None:
    """The profile of `service`, if the harness has one (looked up at call time, so a
    test can add one)."""
    return next((known for known in PROFILES if known.name == service), None)

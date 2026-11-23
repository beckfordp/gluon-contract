# SPDX-License-Identifier: MIT

"""payment-service, functional (gluon all-Rust Stage A, payment): what order-service,
gshop, the admin screens and readiness rely on — payment methods tokenized from a card,
payments, the synchronous authorize (its hold, its decline, its replay) and the
`PaymentAuthorized` it writes to the outbox, and the operator's expire.

Expectations come from the reference: the capture `contracts/payment-service/20261123`
(`http/*.txt`, `db/*.txt`) and the Scala `PaymentMethodRoutes`/`Card`/`Address`/
`PaymentRoutes`/`AuthorizeRoutes`/`ExpiryTriggerRoutes`. Each check starts with a request
to a route the skeleton doesn't serve, so a skeleton is red for its 404.
"""

import json
from datetime import UTC, datetime, timedelta

import pytest
from payment_support import (
    APPROVE,
    DECLINE,
    MISSING,
    ORIGIN,
    TOKEN,
    Db,
    add_method,
    authorize,
    authorized,
    declined,
    event_types,
    expire,
    method,
    new_order,
    outbox,
    payment_row,
    status_of,
)
from support import JSON, answered, call, probe

from gluon_contract.formats import is_uuid
from gluon_contract.harness import Harness

pytestmark = pytest.mark.service("payment-service")
"""payment-service's contract: deselected in a run for another service (RPN-3)."""

PROBE_TIMEOUT_S = 5.0


def error_of(response: object) -> str:
    """The `error` of a JSON error body."""
    body = response.json()  # type: ignore[attr-defined]
    return str(body["error"])


@pytest.mark.behaviour("PAY-F1")
def test_a_card_is_tokenized_and_only_its_last_four_come_back(harness: Harness, db: Db) -> None:
    """201 with id, last4, brand and expiry, never the number; the store keeps
    `tok_<brand>_<last4>` and the billing address. Spaces in the number are allowed; the
    brand is visa (4), mastercard (51-55, 2221-2720), amex (34, 37), else other.

    Source: capture http/method-201-*.txt, db/payment-methods.txt; Scala Card.
    """
    created = answered(add_method(harness, APPROVE), 201, "POST /payments/methods").json()
    assert set(created) == {"id", "last4", "brand", "expiry"}
    assert is_uuid(created["id"])
    assert (created["last4"], created["brand"], created["expiry"]) == ("4242", "visa", "12/99")
    stored = db.execute(
        "select customer_id, card_token, last4, brand, expiry, billing_address"
        " from payment_methods where id = %s",
        (created["id"],),
    ).fetchone()
    assert stored is not None
    assert stored[1:5] == ("tok_visa_4242", "4242", "visa", "12/99")
    assert stored[5]["postalCode"] == "SW1A 1AA"
    for card, brand, last4 in (
        ("5555555555554444", "mastercard", "4444"),
        ("378282246310005", "amex", "0005"),
        ("6011111111111117", "other", "1117"),
    ):
        body = answered(add_method(harness, card), 201, f"card {card}").json()
        assert (body["brand"], body["last4"]) == (brand, last4)


@pytest.mark.behaviour("PAY-F2")
@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"cardNumber": "4242424242424241"}, "Invalid card number"),
        ({"cardNumber": "424242"}, "Invalid card number"),
        ({"cardNumber": "4242abcd42424242"}, "Invalid card number"),
        ({"expiry": "1299"}, "Invalid expiry, expected MM/YY"),
        ({"expiry": "13/99"}, "Invalid expiry, expected MM/YY"),
        ({"expiry": "01/20"}, "Card has expired"),
        ({"customerId": " "}, "customerId is required"),
        (
            {"billingAddress": {"line1": " ", "city": "L", "postalCode": "P", "country": "GB"}},
            "line1 is required",
        ),
        (
            {"billingAddress": {"line1": "1", "city": "", "postalCode": "P", "country": "GB"}},
            "city is required",
        ),
        (
            {"billingAddress": {"line1": "1", "city": "L", "postalCode": " ", "country": "GB"}},
            "postalCode is required",
        ),
        (
            {"billingAddress": {"line1": "1", "city": "L", "postalCode": "P", "country": "gb"}},
            "country must be an ISO 3166-1 alpha-2 code",
        ),
    ],
)
def test_a_card_or_address_that_fails_validation_is_400(
    harness: Harness, changes: dict[str, object], reason: str
) -> None:
    """400 with its JSON reason; nothing stored.

    Source: capture http/method-400-*.txt; Scala Card.validate, Address.validate.
    """
    changes = dict(changes)
    expiry = str(changes.pop("expiry", "12/99"))
    card = str(changes.pop("cardNumber", APPROVE))
    response = add_method(harness, card, expiry=expiry, **changes)
    answered(response, 400, f"POST /payments/methods {changes or card}")
    assert response.json() == {"error": reason}


@pytest.mark.behaviour("PAY-F3")
def test_a_payment_is_created_pending_and_one_per_order(harness: Harness) -> None:
    """201 with the payment `pending` (createdAt = updatedAt); a second for the order is
    409 "Order <id> already has a payment"; a blank orderId or an amount not positive 400
    with its reason; an undecodable body 400.

    Source: capture http/create-*.txt; Scala PaymentRoutes, PaymentRules.
    """
    order = new_order()
    body = json.dumps({"orderId": order, "amountCents": 4999}).encode()
    created = answered(call(harness, "POST", "/payments", body=body, headers=JSON), 201, "create")
    payment = created.json()
    assert set(payment) == {"id", "orderId", "amountCents", "status", "createdAt", "updatedAt"}
    assert (payment["orderId"], payment["amountCents"], payment["status"]) == (
        order,
        4999,
        "pending",
    )
    assert payment["createdAt"] == payment["updatedAt"]
    again = call(harness, "POST", "/payments", body=body, headers=JSON)
    answered(again, 409, "create again")
    assert again.json() == {"error": f"Order {order} already has a payment"}
    for sent, reason in (
        ({"orderId": " ", "amountCents": 1}, "orderId is required"),
        ({"orderId": new_order(), "amountCents": 0}, "amountCents must be positive"),
        ({"orderId": "", "amountCents": -1}, "orderId is required"),
    ):
        refused = call(harness, "POST", "/payments", body=json.dumps(sent).encode(), headers=JSON)
        answered(refused, 400, f"create {sent}")
        assert refused.json() == {"error": reason}
    for raw in (b'{"orderId":', b'{"orderId":"x"}'):
        answered(call(harness, "POST", "/payments", body=raw, headers=JSON), 400, f"create {raw!r}")


@pytest.mark.behaviour("PAY-F4")
def test_a_payment_is_read_and_deleted_by_its_id(harness: Harness) -> None:
    """GET answers the payment; DELETE 204, then 404 on both; an id nothing has 404
    "Payment not found"; a malformed id 400.

    Source: capture http/get-*.txt, delete-*.txt.
    """
    body = json.dumps({"orderId": new_order(), "amountCents": 100}).encode()
    created = answered(call(harness, "POST", "/payments", body=body, headers=JSON), 201, "create")
    payment = created.json()
    path = f"/payments/{payment['id']}"
    assert answered(call(harness, "GET", path), 200, "GET").json() == payment
    missing = answered(call(harness, "GET", f"/payments/{MISSING}"), 404, "GET missing")
    assert missing.json() == {"error": "Payment not found"}
    answered(call(harness, "GET", "/payments/not-a-uuid"), 400, "GET malformed")
    answered(call(harness, "DELETE", path), 204, "DELETE")
    answered(call(harness, "GET", path), 404, "GET deleted")
    answered(call(harness, "DELETE", path), 404, "DELETE again")
    answered(call(harness, "DELETE", "/payments/not-a-uuid"), 400, "DELETE malformed")


@pytest.mark.behaviour("PAY-F5")
def test_an_approved_authorization_holds_and_writes_payment_authorized(
    harness: Harness, db: Db
) -> None:
    """200 {authId "auth_<uuid>", expiresAt seven days on}; the payment is `authorized`
    on that method; one outbox row keyed and correlated by the order, the envelope's
    source payment-service, its payload {orderId, authId, expiresAt, timestamp}.

    Source: capture http/authorize-200.txt, db/payments-after-authorize.txt,
    db/outbox-after-authorize.txt; Scala AuthorizeRoutes, PaymentStore.authorizedEnvelope.
    """
    order = new_order()
    method_id = method(harness)
    before = datetime.now(UTC)
    held = answered(authorize(harness, order, 4999, method_id), 200, "authorize").json()
    assert set(held) == {"authId", "expiresAt"}
    assert held["authId"].startswith("auth_")
    assert is_uuid(held["authId"][5:])
    expires = datetime.fromisoformat(held["expiresAt"])
    assert before + timedelta(days=6) < expires < before + timedelta(days=8)
    row = payment_row(db, order)
    assert row is not None
    assert (row["status"], row["amount_cents"], row["auth_id"]) == (
        "authorized",
        4999,
        held["authId"],
    )
    assert row["payment_method_id"] == method_id
    [written] = outbox(db, order)
    assert written["aggregate_id"] == written["correlation_id"] == order
    event = written["envelope"]
    assert (event["eventType"], event["source"], event["correlationId"]) == (
        "PaymentAuthorized",
        "payment-service",
        order,
    )
    payload = event["payload"]
    assert set(payload) == {"orderId", "authId", "expiresAt", "timestamp"}
    assert (payload["orderId"], payload["authId"], payload["expiresAt"]) == (
        order,
        held["authId"],
        held["expiresAt"],
    )


@pytest.mark.behaviour("PAY-F6")
def test_a_declined_authorization_is_402_and_publishes_nothing(harness: Harness, db: Db) -> None:
    """402 {"error": "Payment declined", "reason": "insufficient_funds"}; the payment is
    `failed` with that reason and no hold; no outbox row; a retry replays the 402.

    Source: capture http/authorize-402-*.txt, db/payments-after-authorize.txt.
    """
    order = new_order()
    method_id = method(harness, DECLINE)
    refused = authorize(harness, order, 4999, method_id)
    answered(refused, 402, "authorize")
    assert refused.json() == {"error": "Payment declined", "reason": "insufficient_funds"}
    row = payment_row(db, order)
    assert row is not None
    assert (row["status"], row["decline_reason"], row["auth_id"]) == (
        "failed",
        "insufficient_funds",
        None,
    )
    assert outbox(db, order) == []
    again = authorize(harness, order, 4999, method_id)
    answered(again, 402, "authorize again")
    assert again.json() == refused.json()


@pytest.mark.behaviour("PAY-F7")
def test_an_authorization_is_replayed_per_order_and_conflicts_are_409(
    harness: Harness, db: Db
) -> None:
    """The same order, amount and method replays the hold (same authId, no second row);
    another amount or method, or a payment with no method (`pending`), is 409 "Order
    already has a payment with a different amount or payment method".

    Source: capture http/authorize-200-replay.txt, authorize-409-*.txt.
    """
    order = new_order()
    method_id = method(harness)
    first = answered(authorize(harness, order, 4999, method_id), 200, "authorize").json()
    replay = answered(authorize(harness, order, 4999, method_id), 200, "replay").json()
    assert replay == first
    assert event_types(db, order) == ["PaymentAuthorized"]
    conflict = "Order already has a payment with a different amount or payment method"
    for amount, other in ((5000, method_id), (4999, method(harness))):
        refused = authorize(harness, order, amount, other)
        answered(refused, 409, f"authorize {amount}")
        assert refused.json() == {"error": conflict}
    pending = new_order()
    body = json.dumps({"orderId": pending, "amountCents": 4999}).encode()
    answered(call(harness, "POST", "/payments", body=body, headers=JSON), 201, "create")
    refused = authorize(harness, pending, 4999, method_id)
    answered(refused, 409, "authorize a pending payment")
    assert refused.json() == {"error": conflict}


@pytest.mark.behaviour("PAY-F8")
def test_an_authorize_request_that_isnt_valid_is_refused(harness: Harness) -> None:
    """A method nothing has is 404 "Payment method not found"; an amount not positive or a
    blank orderId 400 with its reason; a paymentMethodId that isn't a UUID, or an
    undecodable body, 400. An orderId needn't be a UUID.

    Source: capture http/authorize-404-method.txt, authorize-400-*.txt,
    authorize-200-text-order.txt; Scala AuthorizeRoutes.
    """
    method_id = method(harness)
    missing = authorize(harness, new_order(), 4999, MISSING)
    answered(missing, 404, "authorize, method missing")
    assert missing.json() == {"error": "Payment method not found"}
    for order, amount, reason in (
        (new_order(), 0, "amountCents must be positive"),
        ("   ", 4999, "orderId is required"),
    ):
        refused = authorize(harness, order, amount, method_id)
        answered(refused, 400, f"authorize {order!r} {amount}")
        assert refused.json() == {"error": reason}
    answered(authorize(harness, new_order(), 4999, "nope"), 400, "authorize, method id malformed")
    raw = call(harness, "POST", "/payments/authorize", body=b'{"orderId":', headers=JSON)
    answered(raw, 400, "authorize, body undecodable")
    text_order = f"order-{new_order()}"
    answered(authorize(harness, text_order, 100, method_id), 200, "authorize a text orderId")


@pytest.mark.behaviour("PAY-F9")
def test_an_operator_expires_an_authorization_now(harness: Harness, db: Db) -> None:
    """With the operator token: 200 with the payment `voided`, and
    `PaymentAuthorizationExpired` {orderId, timestamp} after `PaymentAuthorized` in the
    outbox; again 409 "Payment is voided, not authorized"; a replayed authorize then 409
    "Order already has a payment in status voided". Without the token, or a wrong one,
    401 "Invalid operator token"; an order with no payment 404 "Payment not found"; a
    declined one 409 "Payment is failed, not authorized".

    Source: capture http/expire-*.txt, authorize-409-expired-replay.txt,
    db/outbox-after-expire.txt; Scala ExpiryTriggerRoutes, ExpirySweep.
    """
    bearer = f"Bearer {TOKEN}"
    order = new_order()
    method_id = method(harness)
    answered(authorize(harness, order, 4999, method_id), 200, "authorize")
    for authorization in (None, "Bearer wrong"):
        refused = expire(harness, order, authorization)
        answered(refused, 401, f"expire with {authorization}")
        assert refused.json() == {"error": "Invalid operator token"}
    assert status_of(db, order) == "authorized"
    expired = answered(expire(harness, order, bearer), 200, "expire").json()
    assert (expired["orderId"], expired["status"]) == (order, "voided")
    assert event_types(db, order) == ["PaymentAuthorized", "PaymentAuthorizationExpired"]
    payload = outbox(db, order)[1]["envelope"]["payload"]
    assert set(payload) == {"orderId", "timestamp"}
    assert payload["orderId"] == order
    again = expire(harness, order, bearer)
    answered(again, 409, "expire again")
    assert again.json() == {"error": "Payment is voided, not authorized"}
    replay = authorize(harness, order, 4999, method_id)
    answered(replay, 409, "authorize after expiry")
    assert replay.json() == {"error": "Order already has a payment in status voided"}
    missing = expire(harness, MISSING, bearer)
    answered(missing, 404, "expire, no payment")
    assert missing.json() == {"error": "Payment not found"}
    failed = expire(harness, declined(harness), bearer)
    answered(failed, 409, "expire a declined payment")
    assert failed.json() == {"error": "Payment is failed, not authorized"}


@pytest.mark.behaviour("PAY-F17")
def test_readiness_follows_postgres(harness: Harness) -> None:
    """Ready while Postgres is; Postgres down, not ready within the probe and a read is
    500; liveness stays.

    Source: Scala HealthRoutes; capture http/health-ready*.txt, get-500-postgres-down.txt.
    """
    authorized(harness)
    ready = probe(harness, "/health/ready", PROBE_TIMEOUT_S)
    assert ready == 200, f"ready: answered {ready}, expected 200"
    harness.postgres.stop()
    try:
        ready = probe(harness, "/health/ready", PROBE_TIMEOUT_S)
        assert ready != 200, f"ready, Postgres down: answered {ready}, expected 503 or nothing"
        answered(call(harness, "GET", "/health"), 200, "health, Postgres down")
        read = probe(harness, f"/payments/{MISSING}", 20.0)
        assert read == 500, f"GET, Postgres down: answered {read}, expected 500"
    finally:
        harness.postgres.start()


@pytest.mark.behaviour("PAY-F18")
def test_gshops_origin_may_call_it_from_the_browser(harness: Harness) -> None:
    """An answer to an origin allows it; the preflight allows POST with
    Content-Type and Authorization for any origin.

    Source: capture http/cors-preflight.txt, cors-simple.txt.
    """
    # A read the store never sees: the check runs after readiness restarts Postgres.
    read = answered(
        call(harness, "GET", "/payments/not-a-uuid", headers=ORIGIN), 400, "GET with Origin"
    )
    assert str(read.header("Access-Control-Allow-Origin")) == "*"
    headers = ORIGIN | {
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "Content-Type, Authorization",
    }
    preflight = call(harness, "OPTIONS", "/payments/authorize", headers=headers)
    answered(preflight, 200, "OPTIONS /payments/authorize")
    assert str(preflight.header("Access-Control-Allow-Origin")) == "*"
    assert "POST" in str(preflight.header("Access-Control-Allow-Methods"))
    allowed = str(preflight.header("Access-Control-Allow-Headers")).lower()
    assert "content-type" in allowed
    assert "authorization" in allowed

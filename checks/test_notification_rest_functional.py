# SPDX-License-Identifier: MIT

"""notification-service's REST surface, functional (gluon RPN-4; ADR 0029; all-Rust
Stage A P0.2): what gshop's admin pages rely on — statuses, which emails, in which
order, with which subject and state — not the bytes (`test_notification_rest_wire.py`).

Expectations come from the reference: the capture
`contracts/notification-service/20261111` (`http/*.txt`) and the Scala service's
`EmailRoutesSuite`. Never from the implementation under test. Nothing creates
`sent_email` rows through the API, so `/emails` checks seed the table with the
capture's own rows (`gluon_contract.sent_email`).
"""

import time

import pytest
from notification_support import (
    FLAKY_EVENT,
    ORIGIN,
    SERVICE,
    Db,
    preflight,
)
from support import call

from gluon_contract.capture import load_exchange
from gluon_contract.expect import assert_same_meaning
from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse
from gluon_contract.notification_scenarios import O_CUST, O_GUEST, U_FLAKY, U_OK
from gluon_contract.sent_email import captured_rows, insert

pytestmark = pytest.mark.service("notification-service")
"""notification-service's contract: deselected in a run for another service (RPN-3)."""

LISTED = ("id", "subject", "recipientEmail", "status")
"""What the admin pages show of each email."""
FAILED = ("id", "status", "sentAt", "failedAt", "error")
"""What a failed send shows."""


def means(response: HttpResponse, captured: str, fields: tuple[str, ...] = LISTED) -> None:
    """The capture's status and, item by item in order, its `fields`."""
    assert_same_meaning(response, captured, fields, service=SERVICE)


# --- GET /emails -------------------------------------------------------------------------------


@pytest.mark.behaviour("NOTIF-F1")
def test_emails_lists_every_email_newest_first(harness: Harness, seeded: object) -> None:
    """200, every row, newest first, each with its subject, recipient and status.

    Source: capture http/emails-all.txt; openapi.yaml ("newest first"); EmailRoutesSuite.
    """
    means(call(harness, "GET", "/emails"), "emails-all")


@pytest.mark.parametrize(
    ("query", "captured"),
    [
        (f"customerId={U_OK}", "emails-customer"),
        (f"orderId={O_CUST}", "emails-order"),
        (f"customerId={U_OK}&orderId={O_CUST}", "emails-both"),
        (f"orderId={O_GUEST}", "emails-guest-order"),
        ("customerId=00000000-0000-0000-0000-000000000000", "emails-none"),
    ],
    ids=["customer", "order", "both", "guest-order", "no-match"],
)
@pytest.mark.behaviour("NOTIF-F2")
def test_emails_filters_by_customer_and_order(
    harness: Harness, seeded: object, query: str, captured: str
) -> None:
    """customerId and orderId each filter, combined with AND; no match is 200 [].

    Source: capture http/<captured>.txt; openapi.yaml ("combined with AND"); EmailRoutesSuite.
    """
    means(call(harness, "GET", f"/emails?{query}"), captured)


@pytest.mark.behaviour("NOTIF-F3")
def test_a_failed_send_shows_when_and_why(harness: Harness, seeded: object, db: Db) -> None:
    """A failed row: status "failed", failedAt set, sentAt null, the error text.

    Source: capture http/emails-after-flaky.txt (the row CAPTURE.sh step 6 made).
    """
    insert(db, [row for row in captured_rows() if row.source_event_id == FLAKY_EVENT])
    try:
        response = call(harness, "GET", f"/emails?customerId={U_FLAKY}")
        means(response, "emails-after-flaky", FAILED)
    finally:
        db.execute("delete from sent_email where source_event_id = %s", (FLAKY_EVENT,))


# --- CORS --------------------------------------------------------------------------------------


@pytest.mark.behaviour("NOTIF-F4")
def test_a_cors_preflight_lets_gshop_call_emails(harness: Harness) -> None:
    """A preflight from gshop's origin for GET with Content-Type is allowed: 200, any
    origin, GET among the methods, Content-Type among the headers.

    Source: capture http/cors-preflight.txt.
    """
    response = preflight(harness, "content-type")
    methods = (response.header("Access-Control-Allow-Methods") or "").replace(" ", "")
    headers = (response.header("Access-Control-Allow-Headers") or "").lower()
    assert (response.status, response.header("Access-Control-Allow-Origin")) == (200, "*"), (
        response.status,
        response.headers,
    )
    assert "GET" in methods.split(","), methods
    assert "content-type" in headers, headers


@pytest.mark.behaviour("NOTIF-F4")
def test_a_cross_origin_request_gets_allow_origin(harness: Harness, seeded: object) -> None:
    """`Access-Control-Allow-Origin: *`, the answer itself unchanged.

    Source: capture http/cors-simple.txt.
    """
    response = call(harness, "GET", "/emails", headers=ORIGIN)
    assert response.header("Access-Control-Allow-Origin") == "*", response.headers
    means(response, "cors-simple")


# --- Health ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "captured"), [("/health", "health"), ("/health/ready", "health-ready")]
)
@pytest.mark.behaviour("NOTIF-F5")
def test_health_endpoints_answer_200(harness: Harness, path: str, captured: str) -> None:
    """200 while up (and, for readiness, while Postgres is up).

    Source: capture http/health.txt and http/health-ready.txt.
    """
    expected = load_exchange(captured, service=SERVICE)
    assert call(harness, "GET", path).status == expected.status


@pytest.mark.isolated
@pytest.mark.behaviour("NOTIF-F5")
def test_readiness_is_503_while_postgres_is_stopped_and_200_once_back(harness: Harness) -> None:
    """/health/ready answers 503 with Postgres stopped, and 200 again once it's back.

    Source: capture http/health-ready-pg-stopped.txt and health-ready-pg-restarted.txt
    (CAPTURE.sh step 8; their bodies are curl's timing trailer, so status only). Runs
    last in the session's REST checks: it stops and restarts the database.
    """
    stopped = load_exchange("health-ready-pg-stopped", service=SERVICE).status
    restarted = load_exchange("health-ready-pg-restarted", service=SERVICE).status
    harness.postgres.stop()
    try:
        assert call(harness, "GET", "/health/ready").status == stopped
    finally:
        harness.postgres.start()
    deadline = time.monotonic() + 30
    while call(harness, "GET", "/health/ready").status != restarted:
        assert time.monotonic() < deadline, "not ready again 30 s after Postgres came back"
        time.sleep(0.2)

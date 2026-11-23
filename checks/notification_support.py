# SPDX-License-Identifier: MIT

"""Shared by notification-service's check modules, functional and wire (gluon all-Rust
Stage A P0.2: a module holds one kind of check, docs/behaviours.md "Kinds of behaviour")."""

import json
import re
import uuid
from collections.abc import Iterator, Sequence
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import psycopg
from support import call

from gluon_contract.capture import load_exchange
from gluon_contract.consumption import Replay, replay
from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse
from gluon_contract.kafka import KafkaBroker, Record
from gluon_contract.notification_scenarios import (
    ADA,
    GUEST,
    O_CUST,
    O_GONE,
    O_GUEST,
    O_NOGUEST,
    U_FLAKY,
    U_GONE,
    U_OK,
    Scenario,
    event_id,
)
from gluon_contract.sent_email import SentEmailRow, captured_rows, rows

SERVICE = "notification-service"
FLAKY_EVENT = "e0000000-0000-4000-8000-000000000050"
"""CAPTURE.sh step 6: the always-failing lookup, sent after the REST surface was recorded."""
TOPIC = "user-events"
GROUP = "notification-service-user-events"
"""The consumer group, as the capture's kafka/consumer-groups.txt names it."""
SUBJECT = "Welcome to gshop"
ORIGIN = {"Origin": "http://localhost:5173"}
"""gshop's dev origin, as CAPTURE.sh sends it."""

type Db = psycopg.Connection[tuple[Any, ...]]


def captured_text(captured: str) -> str:
    """The body of notification-service's captured exchange, as text."""
    return load_exchange(captured, service=SERVICE).text


def preflight(harness: Harness, request_headers: str) -> HttpResponse:
    """OPTIONS /emails asking for GET with `request_headers`, as CAPTURE.sh asks."""
    return call(
        harness,
        "OPTIONS",
        "/emails",
        headers={
            **ORIGIN,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": request_headers,
        },
    )


@dataclass(frozen=True, slots=True)
class Registration:
    """One fresh UserRegistered: its event id, user and address."""

    event_id: str
    user_id: str
    email: str

    @staticmethod
    def fresh() -> "Registration":
        """New throwaway ids and a `contract-<uuid>@example.com` address."""
        return Registration(
            str(uuid.uuid4()), str(uuid.uuid4()), f"contract-{uuid.uuid4()}@example.com"
        )

    def scenario(self, comment: str) -> Scenario:
        """Its record, keyed by the user as user-service publishes it."""
        value = json.dumps(
            {
                "eventId": self.event_id,
                "eventType": "UserRegistered",
                "timestamp": "2026-11-18T12:00:00Z",
                "source": "contract",
                "correlationId": self.user_id,
                "payload": {"userId": self.user_id, "email": self.email},
            },
            separators=(",", ":"),
        )
        return Scenario(TOPIC, self.user_id, value, comment)

    def row(self, status: str, *, error: str | None = None) -> SentEmailRow:
        """A prior row for its event, as a claim left it (`status`), for a seeded state."""
        now = datetime.now(UTC)
        return SentEmailRow(
            id=str(uuid.uuid4()),
            source_event_id=self.event_id,
            event_type="UserRegistered",
            reason=None,
            recipient_type="email",
            recipient_key=self.email,
            customer_id=self.user_id,
            order_id=None,
            subject=SUBJECT,
            body=f"Welcome, {self.email}. Your gshop account is ready.",
            status=status,
            created_at=now,
            sent_at=None,
            failed_at=now if status == "failed" else None,
            error=error,
            recipient_email=None,
        )


# --- the capture's callees (stub.py, CAPTURE.sh step 2) ------------------------------

LOOKUP = re.compile(r"^/(users|orders)/([^/?]+)$")


def _order(order: str, customer: str, guest: str | None) -> dict[str, Any]:
    return {
        "orderId": order,
        "customerId": customer,
        "guestEmail": guest,
        "status": "confirmed",
        "totalCents": 4999,
        "items": [],
        "createdAt": "2026-11-01T10:00:00Z",
    }


USERS: dict[str, tuple[int, Any]] = {
    U_OK: (200, {"userId": U_OK, "email": ADA, "createdAt": "2026-11-01T09:00:00Z"}),
    U_GONE: (404, {"error": "User not found"}),
    U_FLAKY: (500, None),
}
ORDERS: dict[str, tuple[int, Any]] = {
    O_CUST: (200, _order(O_CUST, U_OK, None)),
    O_GUEST: (200, _order(O_GUEST, U_GONE, GUEST)),
    O_NOGUEST: (200, _order(O_NOGUEST, U_GONE, None)),
    O_GONE: (404, {"error": "Order not found"}),
}


def captured_lookup(path: str) -> tuple[int, bytes] | None:
    """`GET /users/{id}` and `GET /orders/{id}` as the capture's stub.py answered: its
    fixtures; any other id 404, or 400 when it isn't 36 characters long. None for any
    other path."""
    match = LOOKUP.match(path)
    if match is None:
        return None
    table, key = USERS if match.group(1) == "users" else ORDERS, match.group(2)
    unknown: tuple[int, Any] = (400, {"error": "Invalid id"}) if len(key) != 36 else (404, None)
    status, body = table.get(key, unknown)
    return status, b"" if body is None else json.dumps(body).encode()


@contextmanager
def callees_as_captured(harness: Harness) -> Iterator[None]:
    """Within the block, user-service's and order-service's stubs answer as the capture's
    did (`captured_lookup`), so the capture's records lead to the capture's rows. On the
    way out both forget their requests: the lookups made here don't count against a later
    check that no lookup was made."""
    stubs = [harness.stubs[callee] for callee in ("user-service", "order-service")]
    with ExitStack() as stack:
        for stub in stubs:
            stack.callback(stub.forget_requests)
            stack.enter_context(stub.answering_gets(captured_lookup))
        yield


def kafka(harness: Harness) -> KafkaBroker:
    """The service's broker."""
    assert harness.kafka is not None, "notification-service's harness starts a broker"
    return harness.kafka


def group(topic: str) -> str:
    """The topic's consumer group, as the capture's kafka/consumer-groups.txt names it."""
    return f"notification-service-{topic}"


def replay_topic(harness: Harness, db: Db, topic: str, records: Sequence[Scenario]) -> Replay:
    """Deletes any row for the records' events, then publishes them to `topic` in order."""
    ids = [r.event_id for r in records if r.event_id is not None]
    db.execute("delete from sent_email where source_event_id = any(%s)", (ids,))
    return replay(kafka(harness), topic, group(topic), records)


def redelivered(scenario: Scenario) -> Scenario:
    """The same record again: same key and value, so the same eventId."""
    return Scenario(scenario.topic, scenario.key, scenario.value, f"{scenario.comment} again")


def row_of(db: Db, n: int) -> SentEmailRow:
    """The one `sent_email` row for the capture's event n."""
    found = rows(db, source_event_id=event_id(n))
    assert len(found) == 1, f"{len(found)} rows for event {n}: {found}"
    return found[0]


def captured_body(n: int) -> str:
    """The body of event n's row in the capture's db/sent-email.jsonl."""
    return next(r.body for r in captured_rows() if r.source_event_id == event_id(n))


def dead_letters(harness: Harness, topic: str) -> list[Record]:
    """Everything on `<topic>-dlq` now: a committed record's dead letter is already there."""
    return kafka(harness).records_now(f"{topic}-dlq")


def dead_lettered(harness: Harness, scenario: Scenario) -> list[Record]:
    """The dead letters of `scenario`'s record: the same value, on its topic's DLQ."""
    return [r for r in dead_letters(harness, scenario.topic) if r.value == scenario.value]


def assert_sent(row: SentEmailRow, subject: str, to: str) -> None:
    """The row is a sent email with `subject` to `to`."""
    seen = (row.subject, row.recipient_email, row.status)
    assert seen == (subject, to, "sent"), row
    assert row.sent_at is not None, row


def assert_unresolved(row: SentEmailRow, error: str) -> None:
    """The row is unresolved for `error`: no recipient, nothing sent."""
    seen = (row.status, row.error, row.recipient_email, row.sent_at)
    assert seen == ("unresolved", error, None, None), row

# SPDX-License-Identifier: MIT

"""Shared by notification-service's check modules, functional and wire (gluon all-Rust
Stage A P0.2: a module holds one kind of check, docs/behaviours.md "Kinds of behaviour")."""

import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import psycopg

from gluon_contract.capture import load_exchange
from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse, request
from gluon_contract.notification_scenarios import Scenario
from gluon_contract.sent_email import SentEmailRow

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


def call(harness: Harness, method: str, path: str, **kwargs: Any) -> HttpResponse:
    """One request to the service under test."""
    return request(harness.base_url, method, path, **kwargs)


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

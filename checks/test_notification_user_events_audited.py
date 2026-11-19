# SPDX-License-Identifier: MIT

"""notification-service's audited send, on user-events (gluon RPN-11-audited).

Every email a consumer sends goes through the audited send (Scala
`EmailClient.audited`, `SentEmailStore`): the event is claimed in `sent_email`, its
recipient resolved, recorded, the email sent and the row marked. Its behaviours are
contract, one check each (product-guidelines), from the reference: the Scala
service's test suites (`EmailClientSuite`, `SentEmailStorePostgresSuite`), gluon's
documented contracts (ADR 0025, ADR 0010, docs/system-design.md) and the capture
(`contracts/notification-service/20261111`). Behaviours 1-7 and 9 of RPN-11's table
are here; 8, an unresolvable recipient, can't occur on user-events (UserRegistered
always carries its address, so nothing is looked up): it comes with order-events.

The records are fresh `UserRegistered` events (throwaway ids, product-guidelines
"Test data"), so the user-events group's replay of the capture is untouched; this
module sorts after it, so its dead letter (check 9) comes after that group's exact
count. A behaviour that needs a prior state starts from a seeded row
(`gluon_contract.sent_email.insert`). Each check waits until the service's consumer
group has committed past its records (`gluon_contract.consumption`).
"""

import json
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import psycopg
import pytest

from gluon_contract.consumption import replay
from gluon_contract.harness import Harness
from gluon_contract.kafka import KafkaBroker
from gluon_contract.notification_scenarios import Scenario
from gluon_contract.postgres import connect
from gluon_contract.sent_email import SentEmailRow, insert, rows

pytestmark = pytest.mark.service("notification-service")
"""notification-service's contract: deselected in a run for another service (RPN-3)."""

TOPIC = "user-events"
GROUP = "notification-service-user-events"
DLQ = f"{TOPIC}-dlq"
SUBJECT = "Welcome to gshop"

type Db = psycopg.Connection[tuple[Any, ...]]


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


@dataclass(frozen=True, slots=True)
class Sends:
    """What the module's records did: the welcome's row after its first delivery, and
    every seeded row as seeded."""

    welcome: Registration
    first_row: SentEmailRow
    unresolved: Registration
    unresolved_row: SentEmailRow
    pending: Registration
    pending_row: SentEmailRow
    failed: Registration
    failed_row: SentEmailRow


def broker(harness: Harness) -> KafkaBroker:
    """The service's broker."""
    assert harness.kafka is not None, "notification-service's harness starts a broker"
    return harness.kafka


def the_row(connection: Db, registration: Registration) -> SentEmailRow:
    """The one `sent_email` row for `registration`'s event."""
    found = rows(connection, source_event_id=registration.event_id)
    assert len(found) == 1, f"{len(found)} rows for event {registration.event_id}: {found}"
    return found[0]


@pytest.fixture(scope="module")
def sends(harness: Harness) -> Sends:
    """Seeds an `unresolved`, a `pending` and a `failed` row for three events; delivers a
    fresh welcome and waits for it; then delivers it again and the three seeded events,
    and waits for all of them."""
    welcome = Registration.fresh()
    unresolved, pending, failed = (Registration.fresh() for _ in range(3))
    seeded = {
        "unresolved": unresolved.row("unresolved", error="unknown_customer:seeded"),
        "pending": pending.row("pending"),
        "failed": failed.row("failed", error="Circuit breaker is open"),
    }
    with connect(harness.postgres.endpoint) as connection:
        insert(connection, list(seeded.values()))
        first = replay(broker(harness), TOPIC, GROUP, [welcome.scenario("a fresh welcome")])
        first.consumed(0)
        first_row = the_row(connection, welcome)
    again = replay(
        broker(harness),
        TOPIC,
        GROUP,
        [
            welcome.scenario("the same event again"),
            unresolved.scenario("an event whose row is unresolved"),
            pending.scenario("an event whose row is pending"),
            failed.scenario("an event whose row is failed"),
        ],
    )
    again.consumed(3)
    return Sends(
        welcome,
        first_row,
        unresolved,
        seeded["unresolved"],
        pending,
        seeded["pending"],
        failed,
        seeded["failed"],
    )


@pytest.mark.behaviour("NOTIF-W12")
def test_a_new_event_is_claimed_before_it_is_sent(sends: Sends) -> None:
    """A new event is claimed first, a `pending` row, and marked sent after the send:
    the row is created before it is sent, by separate writes.

    Source: notification-service EmailClientSuite ("the audited client inserts pending,
    sends, then marks sent") and SentEmailStorePostgresSuite ("claim inserts a pending
    row"); capture db/sent-email.jsonl (every sent row's created_at precedes its sent_at).
    Not documented: docs/implicit-behaviours.md N9.
    """
    row = sends.first_row
    assert row.sent_at is not None, f"not sent: {row}"
    assert row.created_at < row.sent_at, (
        f"claimed at {row.created_at}, sent at {row.sent_at}: the claim must come first"
    )


@pytest.mark.behaviour("NOTIF-F7")
def test_a_carried_address_is_used_without_a_lookup(harness: Harness, sends: Sends) -> None:
    """UserRegistered names its recipient by address: the email goes to that address and
    user-service is never asked for the user.

    Source: docs/system-design.md "Consume-time lookups (ADM-3)" (a lookup only for an
    event without an email); ADR 0025; capture requests.jsonl (no GET /users/ for the
    welcome email).
    """
    welcome = sends.welcome
    assert sends.first_row.status == "sent", f"not sent: {sends.first_row}"
    assert sends.first_row.recipient_email == welcome.email
    stub = harness.stubs["user-service"]
    asked = [r.path for r in stub.requests() if r.path == f"/users/{welcome.user_id}"]
    assert asked == [], f"looked up the user: {asked}"


@pytest.mark.behaviour("NOTIF-F8")
def test_the_resolved_recipient_is_recorded(sends: Sends) -> None:
    """The row records who the email went to and whom it is attributed to: the resolved
    address, and the customer, beside what the event named.

    Source: notification-service EmailClientSuite ("a resolved recipient is persisted
    before the send and used as to") and SentEmailStorePostgresSuite ("markResolved
    records attribution and survives a retry"); ADR 0025 (recipient_email, decision 3).
    """
    row, welcome = sends.first_row, sends.welcome
    assert (row.recipient_type, row.recipient_key) == ("email", welcome.email)
    assert (row.recipient_email, row.customer_id) == (welcome.email, welcome.user_id)


@pytest.mark.behaviour("NOTIF-F6")
def test_a_sent_email_is_marked_sent_with_sent_at(sends: Sends) -> None:
    """Once sent, the row is `sent` with its `sent_at`, and no failure.

    Source: notification-service SentEmailStorePostgresSuite ("markSent records the sent
    timestamp"); capture db/sent-email.jsonl (the welcome row: sent, sent_at set).
    """
    row = sends.first_row
    assert row.status == "sent", f"status {row.status!r}"
    assert row.sent_at is not None
    assert (row.failed_at, row.error) == (None, None)


@pytest.mark.behaviour("NOTIF-F9")
def test_a_duplicate_of_a_sent_event_is_not_sent_again(db: Db, sends: Sends) -> None:
    """The same event delivered again is not sent again: its row is exactly as the first
    delivery left it (the eventId is the idempotency key).

    Source: notification-service EmailClientSuite ("the audited client does not send a
    duplicate sent event again") and SentEmailStorePostgresSuite ("claim is a duplicate
    once the row is sent"); ADR 0025 (the source_event_id claim: retries never
    double-send).
    """
    assert the_row(db, sends.welcome) == sends.first_row


@pytest.mark.behaviour("NOTIF-F11")
def test_a_duplicate_of_an_unresolved_event_is_not_sent_again(db: Db, sends: Sends) -> None:
    """An event whose row is `unresolved` delivered again is not sent: unresolved is
    terminal, the row stays exactly as it was.

    Source: notification-service SentEmailStorePostgresSuite ("markUnresolved is terminal
    and reported as a duplicate"); ADR 0025 (decision 4: unresolved is a terminal
    outcome); docs/system-design.md (`unresolved`, terminal).
    """
    assert the_row(db, sends.unresolved) == sends.unresolved_row


@pytest.mark.behaviour("NOTIF-F10")
def test_a_pending_or_failed_row_is_retried_on_redelivery(db: Db, sends: Sends) -> None:
    """An event whose row is `pending` (a send interrupted) or `failed` is sent when it
    is delivered again, on that same row: now `sent`, the failure cleared.

    Source: notification-service SentEmailStorePostgresSuite ("claim reuses a pending
    row", "claim retries a failed row, clearing the failure"); docs/system-design.md
    (`failed`, retryable). The pending case is not documented:
    docs/implicit-behaviours.md N10.
    """
    for registration, seeded in (
        (sends.pending, sends.pending_row),
        (sends.failed, sends.failed_row),
    ):
        row = the_row(db, registration)
        assert row.id == seeded.id, f"a new row for {seeded.status}: {row}"
        assert row.status == "sent", f"the {seeded.status} row is {row.status!r}: {row}"
        assert row.sent_at is not None
        assert (row.failed_at, row.error) == (None, None), f"failure kept: {row}"
        assert row.recipient_email == registration.email


@pytest.mark.behaviour("NOTIF-F12")
def test_a_transient_failure_is_retried_then_dead_lettered(harness: Harness) -> None:
    """With sent_email unavailable (Postgres stopped), a send fails each time it is
    retried; the record is then dead-lettered as it came (key, value, no headers) and
    the consumer moves on: once Postgres is back it is not sent.

    Source: ADR 0010 (bounded retry, then the topic's DLQ); notification-service
    EmailClientSuite ("the audited client marks failed and rethrows when the send fails":
    a failed send is raised to the consumer's DLQ guard). Runs last: it stops and
    restarts the database.
    """
    outage = Registration.fresh()
    sent = outage.scenario("sent while sent_email is unavailable")
    harness.postgres.stop()
    try:
        record = replay(broker(harness), TOPIC, GROUP, [sent], within_s=60)
        deadline = time.monotonic() + 60
        while not [r for r in broker(harness).records_now(DLQ) if r.value == sent.value]:
            assert time.monotonic() < deadline, "not dead-lettered within 60 s"
            time.sleep(0.2)
        record.consumed(0)
    finally:
        harness.postgres.start()
    letters = [r for r in broker(harness).records_now(DLQ) if r.value == sent.value]
    assert [(r.key, r.value, r.headers) for r in letters] == [(sent.key, sent.value, {})]
    with connect(harness.postgres.endpoint) as connection:
        assert rows(connection, source_event_id=outage.event_id) == []

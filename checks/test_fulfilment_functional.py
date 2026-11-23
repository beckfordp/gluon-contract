# SPDX-License-Identifier: MIT

"""fulfilment-service, functional (gluon all-Rust Stage A, fulfilment): what the gshop
admin fulfilment screen, the demo's simulate-next and the cluster's readiness probe rely
on — the task list and its filter, the operator steps and what they refuse, dispatch and
failure writing `DispatchConfirmed` / `DispatchFailed` to the outbox, simulate-next, the
reconciliation list, readiness and CORS.

Expectations come from the reference: the capture `contracts/fulfilment-service/20261123`
(`http/*.txt`, `db/*.txt`) and the Scala `FulfilmentRoutes`, `FulfilmentLifecycle`,
`FulfilmentEvents`. Each check starts with a call to a route the skeleton doesn't serve,
so a skeleton is red for its 404.
"""

import re
from datetime import datetime

import pytest
from fulfilment_support import (
    ADDRESS,
    ITEMS,
    MISSING,
    ORIGIN,
    Db,
    moved,
    new_task,
    outbox,
    packed,
    state_of,
    step,
    task_of,
    tasks,
)
from support import answered, call, probe

from gluon_contract.harness import Harness

pytestmark = pytest.mark.service("fulfilment-service")
"""fulfilment-service's contract: deselected in a run for another service (RPN-3)."""

PROBE_TIMEOUT_S = 1.0
"""The cluster readiness probe's timeout (the chart's)."""


@pytest.mark.behaviour("FUL-F5")
def test_the_list_is_every_task_oldest_first_filtered_by_state(harness: Harness) -> None:
    """Every task oldest first (createdAt), each {orderId, state, items, shippingAddress,
    trackingNo, carrier, failureReason, createdAt, updatedAt}; `?state=` filters on the
    exact state; an unknown one (lower case, blank) 400 "Unknown state: <s>".

    Source: capture http/list-*.txt; Scala FulfilmentRoutes.list.
    """
    first = new_task(harness)
    second = new_task(harness)
    moved(harness, second, "start-picking")
    listed = [task["orderId"] for task in tasks(harness)]
    assert listed.index(first) < listed.index(second)
    created = [datetime.fromisoformat(task["createdAt"]) for task in tasks(harness)]
    assert created == sorted(created)
    pending = {task["orderId"] for task in tasks(harness, "PENDING")}
    picking = {task["orderId"] for task in tasks(harness, "PICKING")}
    assert (first in pending, second in pending, second in picking) == (True, False, True)
    assert {task["state"] for task in tasks(harness, "PICKING")} == {"PICKING"}
    for state in ("SHIPPED", "pending", ""):
        refused = answered(
            call(harness, "GET", f"/fulfilment-tasks?state={state}"), 400, f"state {state!r}"
        )
        assert refused.json() == {"error": f"Unknown state: {state}"}


@pytest.mark.behaviour("FUL-F6")
def test_start_picking_and_pack_move_the_task_one_step_each_writing_nothing(
    harness: Harness, db: Db
) -> None:
    """start-picking PENDING → PICKING and pack PICKING → PACKED, each 200 with the task,
    updatedAt moved on, no outbox row.

    Source: capture http/start-picking-200.txt, pack-200.txt, db/outbox.txt.
    """
    order = new_task(harness)
    created = task_of(harness, order)
    assert created is not None
    picking = moved(harness, order, "start-picking")
    assert (picking["orderId"], picking["state"]) == (order, "PICKING")
    assert picking["createdAt"] == created["createdAt"]
    assert datetime.fromisoformat(picking["updatedAt"]) > datetime.fromisoformat(
        created["updatedAt"]
    )
    packed_task = moved(harness, order, "pack")
    assert packed_task["state"] == "PACKED"
    assert (packed_task["items"], packed_task["shippingAddress"]) == (ITEMS, ADDRESS)
    assert outbox(db, order) == []


@pytest.mark.behaviour("FUL-F6")
def test_a_step_from_the_wrong_state_is_409_an_unknown_task_404_a_malformed_id_400(
    harness: Harness,
) -> None:
    """A step its state doesn't allow is 409 "Cannot transition order <id> from <STATE>"
    (pack or dispatch while PENDING, start-picking or pack again); a task nothing has 404
    "Fulfilment task not found"; a malformed id 400.

    Source: capture http/*-409-*.txt, *-404.txt, start-picking-400-malformed-id.txt.
    """
    order = new_task(harness)
    dispatch = {"trackingNo": "GLN-1", "carrier": "DHL"}
    for action, body in (("pack", None), ("dispatch", dispatch)):
        refused = answered(step(harness, order, action, body), 409, f"{action} while PENDING")
        assert refused.json() == {"error": f"Cannot transition order {order} from PENDING"}
    moved(harness, order, "start-picking")
    again = answered(step(harness, order, "start-picking"), 409, "start-picking again")
    assert again.json() == {"error": f"Cannot transition order {order} from PICKING"}
    moved(harness, order, "pack")
    answered(step(harness, order, "pack"), 409, "pack again")
    assert state_of(harness, order) == "PACKED"
    for action, body in (
        ("start-picking", None),
        ("pack", None),
        ("dispatch", dispatch),
        ("fail", {"reason": "x"}),
    ):
        missing = answered(step(harness, MISSING, action, body), 404, f"{action} unknown")
        assert missing.json() == {"error": "Fulfilment task not found"}
    malformed = answered(step(harness, "nope", "start-picking"), 400, "malformed id")
    assert malformed.text == "Invalid value for: path parameter orderId"


@pytest.mark.behaviour("FUL-F7")
def test_dispatch_records_the_carrier_and_writes_dispatch_confirmed(
    harness: Harness, db: Db
) -> None:
    """PACKED → DISPATCHED with trackingNo and carrier trimmed, 200 with the task; one
    `DispatchConfirmed` {orderId, trackingNo, items} outbox row keyed and correlated by the
    order, source fulfilment-service; again 409, and fail from DISPATCHED 409.

    Source: capture http/dispatch-200.txt, dispatch-409-again.txt, fail-409-dispatched.txt,
    db/outbox.txt; Scala FulfilmentEvents.dispatchConfirmed.
    """
    order = packed(harness)
    body = {"trackingNo": " GLN-1A2B3C4D ", "carrier": " DHL Express "}
    task = moved(harness, order, "dispatch", body)
    assert (task["state"], task["trackingNo"], task["carrier"], task["failureReason"]) == (
        "DISPATCHED",
        "GLN-1A2B3C4D",
        "DHL Express",
        None,
    )
    (row,) = outbox(db, order)
    assert (row["aggregate_id"], row["correlation_id"]) == (order, order)
    event = row["envelope"]
    assert (event["eventType"], event["source"], event["correlationId"]) == (
        "DispatchConfirmed",
        "fulfilment-service",
        order,
    )
    assert event["payload"] == {"orderId": order, "trackingNo": "GLN-1A2B3C4D", "items": ITEMS}
    answered(step(harness, order, "dispatch", {"trackingNo": "G", "carrier": "D"}), 409, "again")
    answered(step(harness, order, "fail", {"reason": "late"}), 409, "fail when dispatched")
    assert len(outbox(db, order)) == 1


@pytest.mark.behaviour("FUL-F7")
def test_a_dispatch_it_cant_read_is_400_before_the_task_is_looked_up(harness: Harness) -> None:
    """A blank trackingNo or carrier is 400 "trackingNo and carrier are required"; a body
    missing a field or not JSON 400 "Invalid value for: body (…)"; the task stays PACKED.

    Source: capture http/dispatch-400-*.txt.
    """
    order = packed(harness)
    for body in ({"trackingNo": " ", "carrier": "DHL"}, {"trackingNo": "G", "carrier": ""}):
        refused = answered(step(harness, order, "dispatch", body), 400, f"{body}")
        assert refused.json() == {"error": "trackingNo and carrier are required"}
    for raw in (b'{"trackingNo":"GLN-1"}', b'{"trackingNo":'):
        refused = answered(step(harness, order, "dispatch", raw), 400, f"{raw!r}")
        assert refused.text.startswith("Invalid value for: body ("), refused.text
    assert state_of(harness, order) == "PACKED"


@pytest.mark.behaviour("FUL-F8")
def test_fail_from_any_open_state_writes_dispatch_failed(harness: Harness, db: Db) -> None:
    """PENDING, PICKING or PACKED → DISPATCH_FAILED with the reason trimmed, 200 with the
    task; one `DispatchFailed` {orderId, reason} outbox row; again 409.

    Source: capture http/fail-200*.txt, fail-409-again.txt, db/outbox.txt.
    """
    pending = new_task(harness)
    picking = new_task(harness)
    moved(harness, picking, "start-picking")
    packed_order = packed(harness)
    for order in (pending, picking, packed_order):
        task = moved(harness, order, "fail", {"reason": " carrier_unavailable "})
        assert (task["state"], task["failureReason"], task["trackingNo"]) == (
            "DISPATCH_FAILED",
            "carrier_unavailable",
            None,
        )
        (row,) = outbox(db, order)
        assert row["envelope"]["eventType"] == "DispatchFailed"
        assert row["envelope"]["payload"] == {"orderId": order, "reason": "carrier_unavailable"}
        again = answered(step(harness, order, "fail", {"reason": "again"}), 409, "fail again")
        assert again.json() == {"error": f"Cannot transition order {order} from DISPATCH_FAILED"}


@pytest.mark.behaviour("FUL-F8")
def test_a_blank_reason_is_400_even_for_a_task_nothing_has(harness: Harness) -> None:
    """A blank reason is 400 "reason is required", before the task is looked up.

    Source: capture http/fail-400-blank.txt, fail-400-blank-missing.txt.
    """
    order = new_task(harness)
    for target in (order, MISSING):
        refused = answered(step(harness, target, "fail", {"reason": "  "}), 400, target)
        assert refused.json() == {"error": "reason is required"}
    assert state_of(harness, order) == "PENDING"


@pytest.mark.behaviour("FUL-F9")
def test_simulate_next_walks_a_task_to_dispatched(harness: Harness, db: Db) -> None:
    """PENDING → PICKING → PACKED → DISPATCHED, minting a `GLN-` + 8 upper-case hex
    tracking number and carrier DHL Express and writing `DispatchConfirmed`; once terminal
    409 "Order <id> is already DISPATCHED"; `forceFailure: false` advances too.

    Source: capture http/simulate-200-*.txt, simulate-409-terminal.txt.
    """
    order = new_task(harness)
    states = [moved(harness, order, "simulate-next", {})["state"] for _ in range(2)]
    last = moved(harness, order, "simulate-next", {"forceFailure": False})
    assert [*states, last["state"]] == ["PICKING", "PACKED", "DISPATCHED"]
    assert re.fullmatch(r"GLN-[0-9A-F]{8}", str(last["trackingNo"])), last["trackingNo"]
    assert last["carrier"] == "DHL Express"
    (row,) = outbox(db, order)
    assert row["envelope"]["payload"]["trackingNo"] == last["trackingNo"]
    terminal = answered(step(harness, order, "simulate-next", {}), 409, "terminal")
    assert terminal.json() == {"error": f"Order {order} is already DISPATCHED"}


@pytest.mark.behaviour("FUL-F9")
def test_simulate_next_can_force_a_failure(harness: Harness, db: Db) -> None:
    """`forceFailure` fails the task, reason "Simulated dispatch failure" or the one given,
    writing `DispatchFailed`; a task nothing has 404; no body 400.

    Source: capture http/simulate-200-force*.txt, simulate-404.txt,
    simulate-400-no-body.txt.
    """
    default = new_task(harness)
    given = new_task(harness)
    failed = moved(harness, default, "simulate-next", {"forceFailure": True})
    assert (failed["state"], failed["failureReason"]) == (
        "DISPATCH_FAILED",
        "Simulated dispatch failure",
    )
    reasoned = moved(
        harness, given, "simulate-next", {"forceFailure": True, "reason": "lost in transit"}
    )
    assert reasoned["failureReason"] == "lost in transit"
    assert outbox(db, given)[0]["envelope"]["payload"] == {
        "orderId": given,
        "reason": "lost in transit",
    }
    missing = answered(step(harness, MISSING, "simulate-next", {}), 404, "unknown task")
    assert missing.json() == {"error": "Fulfilment task not found"}
    no_body = answered(call(harness, "POST", f"/fulfilment-tasks/{given}/simulate-next"), 400, "")
    assert no_body.text.startswith("Invalid value for: body ("), no_body.text


@pytest.mark.behaviour("FUL-F12")
def test_the_reconciliation_list_is_filtered_by_status_and_order(harness: Harness) -> None:
    """`GET /reconciliations` answers a list; `?status=` open or resolved, another 400
    "Invalid reconciliation status: only 'resolved' is accepted"; an orderId nothing has
    or not a UUID an empty list.

    Source: capture http/recon-*.txt.
    """
    tasks(harness)
    assert isinstance(answered(call(harness, "GET", "/reconciliations"), 200, "all").json(), list)
    for status in ("open", "resolved"):
        listed = answered(call(harness, "GET", f"/reconciliations?status={status}"), 200, status)
        assert {flag["status"] for flag in listed.json()} <= {status}
    refused = answered(call(harness, "GET", "/reconciliations?status=closed"), 400, "closed")
    assert refused.json() == {"error": "Invalid reconciliation status: only 'resolved' is accepted"}
    for order in (MISSING, "nope"):
        none = answered(call(harness, "GET", f"/reconciliations?orderId={order}"), 200, order)
        assert none.json() == []


@pytest.mark.behaviour("FUL-F14")
def test_readiness_follows_postgres(harness: Harness) -> None:
    """Postgres down: not ready within the probe, the list 500; liveness stays.

    Source: capture http/health-*.txt, list-500-postgres-down.txt.
    """
    tasks(harness)
    harness.postgres.stop()
    try:
        ready = probe(harness, "/health/ready", PROBE_TIMEOUT_S)
        assert ready != 200, f"ready, Postgres down: answered {ready}, expected 503 or nothing"
        answered(call(harness, "GET", "/health"), 200, "health, Postgres down")
        read = probe(harness, "/fulfilment-tasks", 20.0)
        assert read == 500, f"list, Postgres down: answered {read}, expected 500"
    finally:
        harness.postgres.start()


@pytest.mark.behaviour("FUL-F15")
def test_gshops_origin_may_call_it_from_the_browser(harness: Harness) -> None:
    """The preflight allows POST with Content-Type and Authorization for any origin; a
    simple request carries the allowed origin.

    Source: capture http/cors-*.txt; Scala Cors.
    """
    simple = call(harness, "GET", "/fulfilment-tasks", headers=ORIGIN)
    answered(simple, 200, "list with Origin")
    assert simple.header("access-control-allow-origin") == "*"
    preflight = call(
        harness,
        "OPTIONS",
        f"/fulfilment-tasks/{MISSING}/dispatch",
        headers=ORIGIN
        | {
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type, Authorization",
        },
    )
    answered(preflight, 200, "preflight")
    methods = {m.strip() for m in str(preflight.header("access-control-allow-methods")).split(",")}
    assert {"GET", "POST", "PATCH"} <= methods
    allowed = str(preflight.header("access-control-allow-headers")).lower()
    assert "content-type" in allowed
    assert "authorization" in allowed

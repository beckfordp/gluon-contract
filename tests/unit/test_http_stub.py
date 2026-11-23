# SPDX-License-Identifier: MIT

"""The scriptable lookup stub (RUST-6.1), exercised over real loopback HTTP."""

import http.client
import json
import socket
import threading
import time

import pytest

from gluon_contract.http_stub import Delay, Hang, HttpStub, Reset, Status
from gluon_contract.services import stub_answer

USER = "691b03e8-f1d7-45d9-a561-5183ffae9d0b"
USERS = stub_answer("user-service")
"""How a stub standing in for user-service answers (its profile's)."""


def get(
    stub: HttpStub, path: str, headers: dict[str, str] | None = None, *, timeout: float = 10
) -> tuple[int, bytes]:
    """One GET, (status, body)."""
    connection = http.client.HTTPConnection("127.0.0.1", stub.port, timeout=timeout)
    try:
        connection.request("GET", path, headers=headers or {})
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def test_a_user_service_stub_finds_a_user_as_user_service_answers() -> None:
    """200 {userId, email, createdAt}, JSON: the answer its profile gives (gluon TD-44)."""
    with HttpStub(USERS) as stub:
        status, body = get(stub, f"/users/{USER}")
    assert status == 200
    assert json.loads(body) == {
        "userId": USER,
        "email": f"{USER}@example.com",
        "createdAt": "2026-11-09T18:43:19.511602Z",
    }


@pytest.mark.parametrize(
    "path",
    [
        "/orders/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        f"/users/{USER}/orders",
        "/",
    ],
)
def test_by_default_any_other_path_is_not_found(path: str) -> None:
    """404, empty: an unscripted user-service stub finds nothing but a user, so it never
    answers another lookup with an empty 200 (RPN-3 review R5)."""
    with HttpStub(USERS) as stub:
        status, body = get(stub, path)
    assert (status, body) == (404, b"")


def test_a_stub_without_answers_finds_nothing() -> None:
    """A service whose profile gives no answers (order-service, unprofiled) is stubbed by
    one that finds nothing until a check scripts it: not even a user."""
    with HttpStub() as stub:
        assert get(stub, f"/users/{USER}") == (404, b"")


def test_a_scripted_status_applies_to_any_path() -> None:
    """A scripted answer is used whatever the path: a check can make any lookup fail."""
    with HttpStub(USERS) as stub:
        stub.script(Status(200), Status(503))
        answers = [get(stub, "/orders/x"), get(stub, "/orders/x")]
    assert answers == [(200, b""), (503, b"")]


def test_scripted_answers_are_used_in_order_then_the_default() -> None:
    """Status(503), Status(404), then the default 200."""
    with HttpStub(USERS) as stub:
        stub.script(Status(503), Status(404))
        statuses = [get(stub, f"/users/{USER}")[0] for _ in range(3)]
    assert statuses == [503, 404, 200]


def test_a_delay_holds_the_answer_back() -> None:
    """Delay(0.5) answers after half a second (with the default unless told otherwise)."""
    with HttpStub(USERS) as stub:
        stub.script(Delay(0.5, Status(502)))
        started = time.monotonic()
        status, _ = get(stub, f"/users/{USER}")
        elapsed = time.monotonic() - started
    assert status == 502
    assert elapsed >= 0.5


def test_a_reset_closes_the_connection_without_an_answer() -> None:
    """The client sees the connection drop."""
    with HttpStub(USERS) as stub:
        stub.script(Reset())
        with pytest.raises((http.client.RemoteDisconnected, ConnectionResetError)):
            get(stub, f"/users/{USER}")
        assert get(stub, f"/users/{USER}")[0] == 200


def test_a_hang_never_answers_and_the_next_request_moves_on() -> None:
    """The client times out; the next request gets the default answer; both are recorded."""
    with HttpStub(USERS) as stub:
        stub.script(Hang())
        with pytest.raises(TimeoutError):
            get(stub, f"/users/{USER}", timeout=0.5)
        assert get(stub, f"/users/{USER}")[0] == 200
        assert len(stub.requests()) == 2


def test_stopping_releases_a_hung_request() -> None:
    """A request still held when the stub stops ends with a dropped connection."""
    outcome: list[BaseException] = []

    def hung_get(stub: HttpStub) -> None:
        try:
            get(stub, f"/users/{USER}")
        except (http.client.RemoteDisconnected, ConnectionError) as error:
            outcome.append(error)

    with HttpStub(USERS) as stub:
        stub.script(Hang())
        client = threading.Thread(target=hung_get, args=(stub,))
        client.start()
        stub.wait_for_requests(1, timeout_s=5)
    client.join(timeout=5)
    assert not client.is_alive()
    assert len(outcome) == 1


def test_every_request_is_recorded_with_its_headers() -> None:
    """Method, path and headers (lower-case names), in arrival order."""
    with HttpStub(USERS) as stub:
        get(stub, f"/users/{USER}", {"traceparent": "00-" + "1" * 32 + "-" + "2" * 16 + "-01"})
        get(stub, "/other")
        requests = stub.requests()
        assert stub.wait_for_requests(2, timeout_s=1) == requests
    assert [(r.method, r.path) for r in requests] == [("GET", f"/users/{USER}"), ("GET", "/other")]
    assert requests[0].headers["traceparent"].startswith("00-111")


def test_waiting_for_requests_times_out_with_what_arrived() -> None:
    """An assertion error naming how many came."""
    with HttpStub(USERS) as stub, pytest.raises(AssertionError, match="0 of 1"):
        stub.wait_for_requests(1, timeout_s=0.2)


def test_the_port_is_free_after_stopping() -> None:
    """Nothing listens once the stub is closed."""
    with HttpStub(USERS) as stub:
        port = stub.port
    with socket.socket() as probe:
        assert probe.connect_ex(("127.0.0.1", port)) != 0


# --- Writes (gluon all-Rust Stage A P0.3: order-service POSTs to payment and inventory) ---


def send(stub: HttpStub, method: str, path: str, body: bytes) -> tuple[int, bytes]:
    """One request with a JSON body, (status, body)."""
    connection = http.client.HTTPConnection("127.0.0.1", stub.port, timeout=10)
    try:
        connection.request(method, path, body=body, headers={"Content-Type": "application/json"})
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def payments(method: str, path: str, body: bytes) -> tuple[int, bytes] | None:
    """A payment-service stand-in: authorizes any POST /payments, echoing its order."""
    if (method, path) == ("POST", "/payments"):
        order = json.loads(body)["orderId"]
        return 201, json.dumps({"orderId": order, "status": "AUTHORIZED"}).encode()
    return None


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_a_stub_without_write_answers_finds_nothing(method: str) -> None:
    with HttpStub() as stub:
        assert send(stub, method, "/payments", b"{}") == (404, b"")


def test_a_write_is_answered_and_recorded_with_its_body() -> None:
    with HttpStub(writes=payments) as stub:
        status, body = send(stub, "POST", "/payments", b'{"orderId":"o-1"}')
        assert (status, json.loads(body)) == (201, {"orderId": "o-1", "status": "AUTHORIZED"})
        assert send(stub, "DELETE", "/payments/o-1", b"") == (404, b"")
        recorded = [(r.method, r.path, r.body) for r in stub.requests()]
    assert recorded == [
        ("POST", "/payments", b'{"orderId":"o-1"}'),
        ("DELETE", "/payments/o-1", b""),
    ]


def test_a_scripted_status_applies_to_writes_too() -> None:
    with HttpStub(writes=payments) as stub:
        stub.script(Status(503))
        assert send(stub, "POST", "/payments", b'{"orderId":"o-1"}') == (503, b"")
        assert send(stub, "POST", "/payments", b'{"orderId":"o-1"}')[0] == 201


def test_writes_can_be_answered_otherwise_for_a_while() -> None:
    """Within `answering_writes`, the given answer decides (by path, say); its None falls
    back to the stub's own; after it, the stub's own again (all-Rust Stage A, order)."""

    def reserve_unavailable(method: str, path: str, body: bytes) -> tuple[int, bytes] | None:
        return (503, b"") if path == "/payments" else None

    with HttpStub(writes=payments) as stub:
        with stub.answering_writes(reserve_unavailable):
            assert send(stub, "POST", "/payments", b'{"orderId":"o-1"}') == (503, b"")
            assert send(stub, "DELETE", "/payments/o-1", b"") == (404, b"")
        assert send(stub, "POST", "/payments", b'{"orderId":"o-1"}')[0] == 201


def test_gets_can_be_answered_otherwise_for_a_while() -> None:
    """Within `answering_gets`, the given answer decides a GET's status and body (an
    order-service unavailable for one order, say); its None falls back to the stub's own
    (all-Rust Stage A, fulfilment)."""

    def found(path: str) -> bytes | None:
        return b'{"id":"o-1"}' if path == "/orders/o-1" else None

    def unavailable(path: str) -> tuple[int, bytes] | None:
        return (503, b"") if path == "/orders/o-2" else None

    with HttpStub(found) as stub:
        with stub.answering_gets(unavailable):
            assert send(stub, "GET", "/orders/o-2", b"") == (503, b"")
            assert send(stub, "GET", "/orders/o-1", b"") == (200, b'{"id":"o-1"}')
            assert send(stub, "GET", "/orders/o-3", b"") == (404, b"")
        assert send(stub, "GET", "/orders/o-2", b"") == (404, b"")


def test_forgotten_requests_are_not_listed_and_the_next_ones_are() -> None:
    """After `forget_requests`, `requests` lists only what arrives afterwards."""
    with HttpStub() as stub:
        get(stub, "/a")
        stub.forget_requests()
        assert stub.requests() == []
        get(stub, "/b")
        assert [r.path for r in stub.requests()] == ["/b"]

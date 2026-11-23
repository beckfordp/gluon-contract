# SPDX-License-Identifier: MIT

"""A scriptable stand-in for a service another one calls (RUST-6.1, RPN-3).

Unscripted, it answers a GET as the profile of the service it stands in for says
(`services.stub_answer`, gluon TD-44): user-service's finds a user (200,
`{userId, email, createdAt}`); anything its answer doesn't know isn't found (404,
empty), so a stub for order-service finds no order. A check scripts the next answers
to be a status, a delay, a hang or a reset connection, and reads back every request
it got. The consumer probe's resilience-wrapped lookup (ADR 0025's recipient lookup,
ADR 0028 decision 8) calls a user-service one; the harness starts one per service a
service calls.
"""

import socket
import threading
import time
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import TracebackType
from typing import Self

HOST = "127.0.0.1"


@dataclass(frozen=True, slots=True)
class Status:
    """Answer with this status (the default body for 200 on a user path, else empty)."""

    code: int


@dataclass(frozen=True, slots=True)
class Delay:
    """Wait `seconds`, then answer as `then` says (the default answer if None)."""

    seconds: float
    then: "Status | None" = None


@dataclass(frozen=True, slots=True)
class Hang:
    """Never answer: hold the request until the stub stops, so only a client timeout ends it."""


@dataclass(frozen=True, slots=True)
class Reset:
    """Close the connection without answering."""


type Behaviour = Status | Delay | Hang | Reset


@dataclass(frozen=True, slots=True)
class StubRequest:
    """One request received: method, path, headers (names lower-case), body."""

    method: str
    path: str
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes = b""


type Answer = Callable[[str], bytes | None]
"""How a stub answers an unscripted GET of a path: the JSON body of a 200, or None for
a 404."""


def no_answer(_path: str) -> None:
    """Finds nothing: a 404 for every path."""
    return None


type WriteAnswer = Callable[[str, str, bytes], tuple[int, bytes] | None]
"""How a stub answers an unscripted POST, PUT, PATCH or DELETE (method, path, body): the
status and JSON body, or None for a 404 (gluon all-Rust Stage A P0.3)."""


def no_write(_method: str, _path: str, _body: bytes) -> None:
    """Accepts no write: a 404 for every one."""
    return None


def no_get(_path: str) -> None:
    """Overrides no GET: the stub's own answer decides."""
    return None


class HttpStub:
    """The stub server; a context manager."""

    def __init__(self, answer: Answer = no_answer, *, writes: WriteAnswer = no_write) -> None:
        """Ready to start; `answer` says how it answers unscripted GETs, `writes` how it
        answers unscripted POSTs, PUTs, PATCHes and DELETEs."""
        self._answer = answer
        self._writes = writes
        self._gets: Callable[[str], tuple[int, bytes] | None] = no_get
        self._script: deque[Behaviour] = deque()
        self._requests: list[StubRequest] = []
        self._lock = threading.Lock()
        self._stopping = threading.Event()
        self._server = ThreadingHTTPServer((HOST, 0), self._handler())
        self._server.daemon_threads = True
        self.port: int = self._server.server_address[1]
        self.url = f"http://{HOST}:{self.port}"
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)

    def __enter__(self) -> Self:
        """Starts serving."""
        self._thread.start()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Releases any hung request, stops serving and frees the port."""
        self._stopping.set()
        self._server.shutdown()
        self._server.server_close()

    def script(self, *behaviours: Behaviour) -> None:
        """Queues the next answers, replacing any still queued."""
        with self._lock:
            self._script = deque(behaviours)

    @contextmanager
    def answering_writes(self, writes: WriteAnswer) -> Iterator[None]:
        """Within the block, `writes` answers unscripted writes first; where it returns None,
        the stub's own answer does (a callee unavailable for one path, say)."""
        own = self._writes

        def first(method: str, path: str, body: bytes) -> tuple[int, bytes] | None:
            answered = writes(method, path, body)
            return own(method, path, body) if answered is None else answered

        self._writes = first
        try:
            yield
        finally:
            self._writes = own

    @contextmanager
    def answering_gets(self, gets: Callable[[str], tuple[int, bytes] | None]) -> Iterator[None]:
        """Within the block, `gets` answers unscripted GETs first, status and body; where it
        returns None, the stub's own answer does (a callee unavailable for one path, say;
        all-Rust Stage A, fulfilment)."""
        self._gets = gets
        try:
            yield
        finally:
            self._gets = no_get

    def requests(self) -> list[StubRequest]:
        """Every request so far, in arrival order."""
        with self._lock:
            return list(self._requests)

    def forget_requests(self) -> None:
        """Forgets every request so far: `requests` starts again from the next one (a
        module's calls kept from the checks after it; all-Rust Stage A, notification)."""
        with self._lock:
            self._requests.clear()

    def wait_for_requests(self, count: int, *, timeout_s: float = 20.0) -> list[StubRequest]:
        """Waits until `count` requests have arrived.

        Raises:
            AssertionError: how many came, if fewer within `timeout_s`.
        """
        deadline = time.monotonic() + timeout_s
        while True:
            got = self.requests()
            if len(got) >= count:
                return got
            if time.monotonic() >= deadline:
                raise AssertionError(f"{len(got)} of {count} requests after {timeout_s}s: {got}")
            time.sleep(0.05)

    def _next(self) -> Behaviour | None:
        with self._lock:
            return self._script.popleft() if self._script else None

    def _record(self, request: StubRequest) -> None:
        with self._lock:
            self._requests.append(request)

    def _handler(self) -> type[BaseHTTPRequestHandler]:
        stub = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self) -> None:
                self._respond("GET")

            def do_POST(self) -> None:
                self._respond("POST")

            def do_PUT(self) -> None:
                self._respond("PUT")

            def do_PATCH(self) -> None:
                self._respond("PATCH")

            def do_DELETE(self) -> None:
                self._respond("DELETE")

            def _respond(self, method: str) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                sent = self.rfile.read(length) if length else b""
                headers = {k.lower(): v for k, v in self.headers.items()}
                stub._record(StubRequest(method, self.path, headers, sent))
                behaviour = stub._next()
                if isinstance(behaviour, Delay):
                    time.sleep(behaviour.seconds)
                    behaviour = behaviour.then
                if isinstance(behaviour, Hang):
                    stub._stopping.wait()
                    self.close_connection = True
                    return
                if isinstance(behaviour, Reset):
                    self.close_connection = True
                    self.connection.shutdown(socket.SHUT_RDWR)
                    return
                if method == "GET":
                    answered = stub._gets(self.path)
                    if answered is None:
                        found = stub._answer(self.path)
                        answered = None if found is None else (200, found)
                else:
                    answered = stub._writes(method, self.path, sent)
                default, found_body = (404, b"") if answered is None else answered
                status = default if behaviour is None else behaviour.code
                body = found_body if status == default else b""
                self.send_response(status)
                if body:
                    self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: object) -> None:
                """Quiet: the harness reports, not the server."""

        return Handler

# SPDX-License-Identifier: MIT

"""The callees for capture.sh: the harness's own stubs for inventory-service and
payment-service, answering as their profiles say (gluon_contract.services), so the
capture sees what the checks' run sees.

    uv run python contracts/order-service/capture_stubs.py OUT

Writes OUT/stubs/urls.env (INVENTORY_SERVICE_URL, PAYMENT_SERVICE_URL); while
OUT/stubs/<service>-503 exists, that stub answers every request 503 (an unavailable
callee); on SIGTERM writes every request each stub got to OUT/stubs/<service>.txt.
"""

import signal
import sys
import threading
from pathlib import Path

from gluon_contract.http_stub import HttpStub
from gluon_contract.services import stub_answer, stub_writes, variable_prefix

CALLEES = ("inventory-service", "payment-service")


def main(out: Path) -> None:
    stubs_dir = out / "stubs"
    stubs_dir.mkdir(parents=True, exist_ok=True)
    stubs: dict[str, HttpStub] = {}
    for service in CALLEES:
        writes = stub_writes(service)
        flag = stubs_dir / f"{service}-503"

        def answer(
            method: str, path: str, body: bytes, writes=writes, flag=flag
        ) -> tuple[int, bytes] | None:
            return (503, b"") if flag.exists() else writes(method, path, body)

        stubs[service] = HttpStub(stub_answer(service), writes=answer).__enter__()
    lines = [f"{variable_prefix(name)}_URL={stub.url}" for name, stub in stubs.items()]
    (stubs_dir / "urls.env").write_text("\n".join(lines) + "\n", encoding="utf-8")
    stopped = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stopped.set())
    stopped.wait()
    for name, stub in stubs.items():
        with (stubs_dir / f"{name}.txt").open("w", encoding="utf-8") as log:
            for request in stub.requests():
                log.write(f"{request.method} {request.path} {request.body.decode()}\n")
        stub.__exit__(None, None, None)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

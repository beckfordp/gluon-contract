# SPDX-License-Identifier: MIT

"""The callee for capture.sh: the harness's own stub for order-service, answering as its
profile says (gluon_contract.services), so the capture sees what the checks' run sees.

    uv run python contracts/fulfilment-service/capture_stubs.py OUT

Writes OUT/stubs/urls.env (ORDER_SERVICE_URL); while OUT/stubs/order-service-503 exists,
the stub answers every request 503 (an unavailable callee); on SIGTERM writes every
request it got to OUT/stubs/order-service.txt.
"""

import signal
import sys
import threading
from pathlib import Path

from gluon_contract.http_stub import HttpStub
from gluon_contract.services import stub_answer, stub_writes, variable_prefix

CALLEES = ("order-service",)


def main(out: Path) -> None:
    stubs_dir = out / "stubs"
    stubs_dir.mkdir(parents=True, exist_ok=True)
    stubs: dict[str, HttpStub] = {}
    overrides = []  # held: a dropped context manager would restore the stub's own answer
    for service in CALLEES:
        writes = stub_writes(service)
        flag = stubs_dir / f"{service}-503"

        def answer(
            method: str, path: str, body: bytes, writes=writes, flag=flag
        ) -> tuple[int, bytes] | None:
            return (503, b"") if flag.exists() else writes(method, path, body)

        def gets(path: str, flag=flag) -> tuple[int, bytes] | None:
            return (503, b"") if flag.exists() else None

        stub = HttpStub(stub_answer(service), writes=answer).__enter__()
        override = stub.answering_gets(gets)
        override.__enter__()
        overrides.append(override)
        stubs[service] = stub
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

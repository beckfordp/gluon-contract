# SPDX-License-Identifier: MIT

"""A throwaway Redis for a service that reads `REDIS_URI` (gluon all-Rust Stage A,
cart): `redis-server` from `REDIS_SERVER` or the PATH, on a free loopback port, with
nothing saved to disk. A check can stop it (Redis down) and start it again on the same
port; `command` runs `redis-cli` against it."""

import os
import shutil
import socket
import subprocess
import time
from pathlib import Path
from types import TracebackType
from typing import Self

from gluon_contract.ports import free_port

HOST = "127.0.0.1"
READY_S = 10.0


def _binary(name: str, variable: str | None = None) -> str:
    chosen = os.environ.get(variable) if variable else None
    if chosen:
        if not Path(chosen).is_file():
            raise FileNotFoundError(f"{variable}={chosen} doesn't exist")
        return chosen
    found = shutil.which(name)
    if found is None:
        raise FileNotFoundError(
            f"{name} isn't on the PATH: brew install redis, or set REDIS_SERVER"
        )
    return found


class ThrowawayRedis:
    """A redis-server process; a context manager."""

    def __init__(self) -> None:
        """Ready to start, on a free port."""
        self.port = free_port()
        self.url = f"redis://{HOST}:{self.port}"
        self._process: subprocess.Popen[bytes] | None = None
        self._server = ""

    def __enter__(self) -> Self:
        """Starts it and waits until it answers."""
        self._server = _binary("redis-server", "REDIS_SERVER")
        self.start_again()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        """Stops it."""
        self.stop()

    def start_again(self) -> None:
        """Starts a fresh server on the same port (no data survives) and waits for it.

        Raises:
            TimeoutError: if it doesn't accept connections within 10 s.
        """
        self._process = subprocess.Popen(
            [
                self._server,
                "--port",
                str(self.port),
                "--bind",
                HOST,
                "--save",
                "",
                "--appendonly",
                "no",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        deadline = time.monotonic() + READY_S
        while time.monotonic() < deadline:
            try:
                with socket.create_connection((HOST, self.port), timeout=0.5):
                    return
            except OSError:
                time.sleep(0.05)
        self.stop()
        raise TimeoutError(f"redis-server on {self.port} not up within {READY_S}s")

    def stop(self) -> None:
        """Stops the server, if running; its port is free after."""
        if self._process is not None and self._process.poll() is None:
            self._process.kill()
            self._process.wait()
        self._process = None

    def command(self, *args: str) -> str:
        """One command through the server's own redis-cli: its reply, stripped."""
        cli = str(Path(self._server).with_name("redis-cli"))
        if not Path(cli).is_file():
            cli = _binary("redis-cli")
        result = subprocess.run(
            [cli, "-h", HOST, "-p", str(self.port), *args],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.stdout.strip()

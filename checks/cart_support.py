# SPDX-License-Identifier: MIT

"""Shared by cart-service's checks (gluon all-Rust Stage A, cart): requests to the
service under test, and failures that say what it answered (verify-port's
`--expect-red "answered 404"` matches them)."""

import json
from typing import Any

from support import JSON

from gluon_contract.capture import load_exchange
from gluon_contract.harness import Harness
from gluon_contract.http import HttpResponse, request

SERVICE = "cart-service"
MISSING = "00000000-0000-4000-8000-000000000000"
"""A well-formed cart id no cart has (the capture's)."""
ORIGIN = {"Origin": "http://localhost:5173"}
"""gshop's dev origin, as the capture sends it."""


def call(harness: Harness, method: str, path: str, **kwargs: Any) -> HttpResponse:
    """One request to the service under test."""
    return request(harness.base_url, method, path, **kwargs)


def answered(response: HttpResponse, status: int, what: str) -> HttpResponse:
    """`response`, when its status is `status`.

    Raises:
        AssertionError: "<what>: answered <status>, expected …" with the body.
    """
    if response.status != status:
        raise AssertionError(
            f"{what}: answered {response.status}, expected {status}; body {response.body[:200]!r}"
        )
    return response


def new_cart(harness: Harness) -> dict[str, Any]:
    """A fresh cart, as `POST /carts` answers it."""
    body: dict[str, Any] = answered(call(harness, "POST", "/carts"), 201, "POST /carts").json()
    return body


def add(harness: Harness, cart: str, sku: str, quantity: int) -> HttpResponse:
    """`POST /carts/{cart}/items` with that line."""
    payload = json.dumps({"sku": sku, "quantity": quantity}).encode()
    return call(harness, "POST", f"/carts/{cart}/items", body=payload, headers=JSON)


def captured_json(name: str) -> Any:
    """The JSON body of the capture's `http/<name>.txt`."""
    return load_exchange(name, service=SERVICE).json()

# SPDX-License-Identifier: MIT

"""Shared by catalog-service's checks (gluon all-Rust Stage A, catalog): entries made
through the API and the capture's bodies."""

import json
import uuid
from typing import Any

from support import JSON, answered, call

from gluon_contract.capture import load_exchange
from gluon_contract.harness import Harness

SERVICE = "catalog-service"
MISSING = "00000000-0000-4000-8000-000000000000"
"""A well-formed id no entry has (the capture's)."""
ORIGIN = {"Origin": "http://localhost:5173"}
"""gshop's dev origin, as the capture sends it."""


def entry_body(**fields: Any) -> bytes:
    """A create body: a valid entry with a fresh sku, `fields` overriding."""
    body = {
        "name": "Classic Mug",
        "description": "350ml stoneware mug",
        "priceCents": 1299,
        "sku": f"SKU-{uuid.uuid4().hex[:8]}",
    }
    return json.dumps(body | fields).encode()


def new_entry(harness: Harness, **fields: Any) -> dict[str, Any]:
    """A fresh entry, as `POST /catalogs` answers it."""
    response = call(harness, "POST", "/catalogs", body=entry_body(**fields), headers=JSON)
    created: dict[str, Any] = answered(response, 201, "POST /catalogs").json()
    return created


def flush_cache(harness: Harness) -> None:
    """Empties the list cache, so the next page comes from Postgres."""
    assert harness.redis is not None
    harness.redis.command("FLUSHALL")


def captured_json(name: str) -> Any:
    """The JSON body of the capture's `http/<name>.txt`."""
    return load_exchange(name, service=SERVICE).json()

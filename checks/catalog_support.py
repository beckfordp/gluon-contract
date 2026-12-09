# SPDX-License-Identifier: MIT

"""Shared by catalog-service's checks (gluon all-Rust Stage A, catalog; ADM-12..18
catch-up): entries made through the API and the capture's bodies."""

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
OPERATOR = {"Authorization": "Bearer dev-operator-token"}
"""The operator token writes need (ADM-16): `OPERATOR_TOKEN`'s default, which the
harness leaves unset and gluon-local keeps, so isolated and cluster mode agree."""
WRITE = JSON | OPERATOR
"""Headers for a write with a JSON body."""


def entry_body(**fields: Any) -> bytes:
    """A create body: a valid entry with a fresh sku, `fields` overriding."""
    body = {
        "name": "Classic Mug",
        "description": "350ml stoneware mug",
        "priceCents": 1299,
        "sku": f"SKU-{uuid.uuid4().hex[:8]}",
    }
    return json.dumps(body | fields).encode()


def update_body(**fields: object) -> bytes:
    """A PATCH/PUT body, `fields` overriding a valid one."""
    body = {"name": "Classic Mug v2", "description": "350ml", "priceCents": 1499}
    return json.dumps(body | fields).encode()


def new_entry(harness: Harness, **fields: Any) -> dict[str, Any]:
    """A fresh entry, as `POST /catalogs` answers it."""
    response = call(harness, "POST", "/catalogs", body=entry_body(**fields), headers=WRITE)
    created: dict[str, Any] = answered(response, 201, "POST /catalogs").json()
    return created


def read_entry(harness: Harness, entry_id: str) -> dict[str, Any]:
    """`GET /catalogs/{id}`, which must answer 200."""
    response = call(harness, "GET", f"/catalogs/{entry_id}")
    read: dict[str, Any] = answered(response, 200, "GET /catalogs/{id}").json()
    return read


def page(harness: Harness, query: str = "") -> tuple[list[dict[str, Any]], int]:
    """`GET /catalogs<query>`: the entries and `X-Total-Count`."""
    response = answered(call(harness, "GET", f"/catalogs{query}"), 200, f"GET /catalogs{query}")
    return response.json(), int(str(response.header("X-Total-Count")))


def flush_cache(harness: Harness) -> None:
    """Empties the list cache (and its generation), so the next page comes from Postgres."""
    assert harness.redis is not None
    harness.redis.command("FLUSHALL")


def captured_json(name: str) -> Any:
    """The JSON body of the capture's `http/<name>.txt`."""
    return load_exchange(name, service=SERVICE).json()

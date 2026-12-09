# SPDX-License-Identifier: MIT

"""catalog-service, docs (gluon all-Rust Stage A, catalog; decisions D1, D2): the pages a
person reads — Swagger UI on the OpenAPI document of the routes served, and the
AsyncAPI document and its page.

Reference: capture `contracts/catalog-service/20261209` (`openapi.yaml`, `http/docs*.txt`).
The Scala service serves no AsyncAPI either (`http/asyncapi-*.txt`: 404); D2 has every port
serve one, empty here (all-Rust plan, decision A6).
"""

import pytest
import yaml
from support import answered, call

from gluon_contract.capture import capture_file
from gluon_contract.harness import Harness

pytestmark = pytest.mark.service("catalog-service")

METHODS = {"get", "put", "post", "delete", "patch", "head", "options"}


def operations(document: dict[str, object]) -> set[tuple[str, str]]:
    """Every (method, path) the document describes."""
    paths = document.get("paths") or {}
    assert isinstance(paths, dict)
    return {(m, p) for p, item in paths.items() for m in item if m in METHODS}


def described(document: dict[str, object]) -> dict[tuple[str, str], tuple[set[str], set[str]]]:
    """Each operation's documented statuses and query/header parameter names."""
    paths = document.get("paths") or {}
    assert isinstance(paths, dict)
    return {
        (m, p): (
            {str(code) for code in (op.get("responses") or {})},
            {x["name"] for x in op.get("parameters") or [] if x.get("in") in ("query", "header")},
        )
        for p, item in paths.items()
        for m, op in item.items()
        if m in METHODS
    }


@pytest.mark.behaviour("CATALOG-D1")
def test_swagger_ui_loads_the_document_of_the_routes_served(harness: Harness) -> None:
    """/docs/ is Swagger UI; /docs/docs.yaml is OpenAPI 3 describing exactly the Scala
    service's operations (the catalogs routes and the two health checks).

    Source: capture openapi.yaml, http/docs-slash.txt.
    """
    page = answered(call(harness, "GET", "/docs/"), 200, "GET /docs/")
    assert "swagger-ui" in page.text.lower()
    served = answered(call(harness, "GET", "/docs/docs.yaml"), 200, "GET /docs/docs.yaml")
    document = yaml.safe_load(served.text)
    assert str(document["openapi"]).startswith("3.")
    reference = yaml.safe_load(capture_file("openapi.yaml", service="catalog-service").read_text())
    assert operations(document) == operations(reference)


@pytest.mark.behaviour("CATALOG-D1")
def test_the_document_describes_the_statuses_and_parameters(harness: Harness) -> None:
    """Each operation documents the Scala service's statuses (the writes' 401, POST's
    409) and its query and header parameters (`status`, `q`, `Authorization`).

    Source: capture openapi.yaml; catalog-operator-token, catalog-retire and
    catalog-search contract-deltas (docs).
    """
    served = answered(call(harness, "GET", "/docs/docs.yaml"), 200, "GET /docs/docs.yaml")
    reference = yaml.safe_load(capture_file("openapi.yaml", service="catalog-service").read_text())
    ours, theirs = described(yaml.safe_load(served.text)), described(reference)
    differing = {op: (ours.get(op), want) for op, want in theirs.items() if ours.get(op) != want}
    assert not differing, f"(served, reference) per operation: {differing}"


@pytest.mark.behaviour("CATALOG-D2")
def test_the_asyncapi_document_and_its_page_say_it_publishes_nothing(harness: Harness) -> None:
    """/docs/asyncapi.json is an AsyncAPI 3 document with no channels; its page at
    /docs/asyncapi/ says so.

    Source: Stage A decision D2; Scala catalog-service publishes and consumes nothing
    (no Kafka in its build).
    """
    served = answered(call(harness, "GET", "/docs/asyncapi.json"), 200, "GET asyncapi.json")
    document = served.json()
    assert str(document["asyncapi"]).startswith("3.")
    assert not document.get("channels")
    page = answered(call(harness, "GET", "/docs/asyncapi/"), 200, "GET /docs/asyncapi/")
    assert "publishes and consumes nothing" in page.text

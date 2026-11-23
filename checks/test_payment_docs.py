# SPDX-License-Identifier: MIT

"""payment-service, docs (gluon all-Rust Stage A, payment; decisions D1, D2): the pages a
person reads — Swagger UI on the OpenAPI document of the routes served, and the AsyncAPI
document of what it publishes (through the outbox) and consumes, and its page.

Reference: capture `contracts/payment-service/20261123` (`openapi.yaml`,
`http/docs*.txt`, `http/asyncapi-*.txt`).
"""

import pytest
import yaml
from support import answered, call

from gluon_contract.capture import capture_file, load_exchange
from gluon_contract.harness import Harness

pytestmark = pytest.mark.service("payment-service")

METHODS = {"get", "put", "post", "delete", "patch", "head", "options"}


def operations(document: dict[str, object]) -> set[tuple[str, str]]:
    """Every (method, path) the document describes."""
    paths = document.get("paths") or {}
    assert isinstance(paths, dict)
    return {(m, p) for p, item in paths.items() for m in item if m in METHODS}


@pytest.mark.behaviour("PAY-D1")
def test_swagger_ui_loads_the_document_of_the_routes_served(harness: Harness) -> None:
    """/docs/ is Swagger UI; /docs/docs.yaml is OpenAPI 3 describing exactly the Scala
    service's operations (methods, payments, authorize, expire, reconciliations and the two
    health checks).

    Source: capture openapi.yaml, http/docs-slash.txt.
    """
    page = answered(call(harness, "GET", "/docs/"), 200, "GET /docs/")
    assert "swagger-ui" in page.text.lower()
    served = answered(call(harness, "GET", "/docs/docs.yaml"), 200, "GET /docs/docs.yaml")
    document = yaml.safe_load(served.text)
    assert str(document["openapi"]).startswith("3.")
    reference = yaml.safe_load(capture_file("openapi.yaml", service="payment-service").read_text())
    assert operations(document) == operations(reference)


@pytest.mark.behaviour("PAY-D2")
def test_the_asyncapi_document_and_its_page_describe_what_it_sends_and_receives(
    harness: Harness,
) -> None:
    """/docs/asyncapi.json is AsyncAPI 3: `payment-events` sent (PaymentAuthorized,
    PaymentCaptured, PaymentFailed, PaymentAuthorizationExpired), `fulfilment-events`
    (DispatchConfirmed, DispatchFailed) and `order-events` (OrderCancelled) received,
    each payload's required fields as Scala's; its page at /docs/asyncapi/ names them.

    Source: capture http/asyncapi-json.txt, asyncapi-slash.txt; Scala AsyncApiChannels.
    """
    served = answered(call(harness, "GET", "/docs/asyncapi.json"), 200, "GET asyncapi.json")
    document = served.json()
    assert str(document["asyncapi"]).startswith("3.")
    reference = load_exchange("asyncapi-json", service="payment-service").json()
    assert shape(document) == shape(reference)
    page = answered(call(harness, "GET", "/docs/asyncapi/"), 200, "GET /docs/asyncapi/")
    for name in (
        "payment-events",
        "PaymentAuthorized",
        "PaymentCaptured",
        "PaymentFailed",
        "PaymentAuthorizationExpired",
        "fulfilment-events",
        "DispatchConfirmed",
        "DispatchFailed",
        "order-events",
        "OrderCancelled",
    ):
        assert name in page.text, name


def shape(document: dict[str, object]) -> dict[str, object]:
    """Per channel: its messages' required payload fields and its operation's action."""
    channels = document.get("channels") or {}
    operations = document.get("operations") or {}
    assert isinstance(channels, dict)
    assert isinstance(operations, dict)
    actions = {
        str(op["channel"]["$ref"]).rsplit("/", 1)[-1]: op["action"] for op in operations.values()
    }
    return {
        name: (
            {
                m: sorted(msg["payload"].get("required", []))
                for m, msg in channel["messages"].items()
            },
            actions.get(name),
        )
        for name, channel in channels.items()
    }

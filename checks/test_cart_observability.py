# SPDX-License-Identifier: MIT

"""cart-service: what gluon's dashboards, alert rules and log pipeline read
(docs/behaviours.md, kind observability; each row names its consumers). Runs after the
functional checks: see `observability_support`.
"""

import pytest
from observability_support import assert_exposes, assert_logs_as_the_pipeline_reads
from support import new_traceparent

from gluon_contract.harness import Harness

pytestmark = pytest.mark.service("cart-service")


@pytest.mark.behaviour("CART-O1")
def test_logs_are_what_filebeat_decodes_and_kibana_shows(harness: Harness) -> None:
    """JSON lines Filebeat decodes, with the fields Kibana's saved search shows.

    Source: capture stdout.log; gluon filebeat.yml, jobs/kibana-setup.yaml.
    """
    assert_logs_as_the_pipeline_reads(harness, new_traceparent())


@pytest.mark.behaviour("CART-O2")
def test_cart_operations_total(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "cart_operations_total", "counter", frozenset({"operation", "outcome"}))


@pytest.mark.behaviour("CART-O3")
def test_db_client_operation_duration_seconds(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(
        harness, "db_client_operation_duration_seconds", "histogram", frozenset({"db_operation"})
    )


@pytest.mark.behaviour("CART-O4")
def test_http_server_request_duration_seconds(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(
        harness,
        "http_server_request_duration_seconds",
        "histogram",
        frozenset({"http_request_method", "http_response_status_code", "http_route"}),
    )

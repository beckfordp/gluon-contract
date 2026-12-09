# SPDX-License-Identifier: MIT

"""fulfilment-service: what gluon's dashboards, alert rules and log pipeline read
(docs/behaviours.md, kind observability; each row names its consumers). Runs after the
functional checks: see `observability_support`.
"""

import pytest
from observability_support import assert_exposes, assert_logs_as_the_pipeline_reads
from support import new_traceparent

from gluon_contract.harness import Harness

pytestmark = pytest.mark.service("fulfilment-service")


@pytest.mark.behaviour("FUL-O1")
def test_logs_are_what_filebeat_decodes_and_kibana_shows(harness: Harness) -> None:
    """JSON lines Filebeat decodes, with the fields Kibana's saved search shows.

    Source: capture stdout.log; gluon filebeat.yml, jobs/kibana-setup.yaml.
    """
    assert_logs_as_the_pipeline_reads(harness, new_traceparent())


@pytest.mark.behaviour("FUL-O2")
def test_db_client_connection_count(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(
        harness,
        "db_client_connection_count",
        "gauge",
        frozenset({"db_client_connection_pool_name"}),
    )


@pytest.mark.behaviour("FUL-O3")
def test_db_client_connection_pending_requests(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(
        harness,
        "db_client_connection_pending_requests",
        "gauge",
        frozenset({"db_client_connection_pool_name"}),
    )


@pytest.mark.behaviour("FUL-O4")
def test_db_client_connection_wait_time_seconds(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(
        harness,
        "db_client_connection_wait_time_seconds",
        "histogram",
        frozenset({"db_client_connection_pool_name"}),
    )


@pytest.mark.behaviour("FUL-O5")
def test_db_client_operation_duration_seconds(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(
        harness, "db_client_operation_duration_seconds", "histogram", frozenset({"db_operation"})
    )


@pytest.mark.behaviour("FUL-O6")
def test_fulfilment_backlog_oldest_age_seconds(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "fulfilment_backlog_oldest_age_seconds", "gauge", frozenset({"state"}))


@pytest.mark.behaviour("FUL-O7")
def test_fulfilment_backlog_size(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "fulfilment_backlog_size", "gauge", frozenset({"state"}))


@pytest.mark.behaviour("FUL-O8")
def test_fulfilment_step_duration_seconds(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(
        harness, "fulfilment_step_duration_seconds", "histogram", frozenset({"from", "to"})
    )


@pytest.mark.behaviour("FUL-O9")
def test_fulfilment_tasks_total(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "fulfilment_tasks_total", "counter", frozenset())


@pytest.mark.behaviour("FUL-O10")
def test_fulfilment_transitions_total(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "fulfilment_transitions_total", "counter", frozenset({"to"}))


@pytest.mark.behaviour("FUL-O11")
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


@pytest.mark.behaviour("FUL-O12")
def test_purekafka_circuit_breaker_state(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "purekafka_circuit_breaker_state", "gauge", frozenset())


@pytest.mark.behaviour("FUL-O13")
def test_purekafka_consumer_event_age_seconds(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(
        harness,
        "purekafka_consumer_event_age_seconds",
        "histogram",
        frozenset({"messaging_consumer_group_name"}),
    )


@pytest.mark.behaviour("FUL-O14")
def test_purekafka_dlq_published_total(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "purekafka_dlq_published_total", "counter", frozenset())


@pytest.mark.behaviour("FUL-O15")
def test_purekafka_retry_attempts_total(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "purekafka_retry_attempts_total", "counter", frozenset({"outcome"}))


@pytest.mark.behaviour("FUL-O16")
def test_purerest_circuit_breaker_state(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "purerest_circuit_breaker_state", "gauge", frozenset())


@pytest.mark.behaviour("FUL-O17")
def test_purerest_retry_attempts_total(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "purerest_retry_attempts_total", "counter", frozenset({"outcome"}))


@pytest.mark.behaviour("FUL-O18")
def test_reconciliation_flags_recorded_total(harness: Harness) -> None:
    """Its type and the label names its consumers query.

    Source: capture metrics.txt; the row's Consumer cell.
    """
    assert_exposes(harness, "reconciliation_flags_recorded_total", "counter", frozenset({"reason"}))

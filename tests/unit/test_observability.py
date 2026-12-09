# SPDX-License-Identifier: MIT

"""What the dashboards and alert rules read, and what a port owes of it."""

from pathlib import Path

from gluon_contract.metrics import MetricShape
from gluon_contract.observability import (
    Consumed,
    Owed,
    consumed,
    consumers,
    family,
    missing,
    owed,
    references,
)

GLUON = Path(__file__).resolve().parents[4]


def test_a_series_names_its_family() -> None:
    exposed = {
        "http_server_request_duration_seconds": MetricShape("histogram", frozenset(), ()),
        "payments_uncaptured_count": MetricShape("gauge", frozenset(), ()),
        "payments_uncaptured": MetricShape("gauge", frozenset(), ()),
    }
    assert family("http_server_request_duration_seconds_bucket", exposed) == (
        "http_server_request_duration_seconds"
    )
    assert family("payments_uncaptured_count", exposed) == "payments_uncaptured_count"
    assert family("orders_placed_total", exposed) is None


def test_a_query_reads_its_series_with_their_matchers_and_grouping() -> None:
    query = (
        "histogram_quantile(0.95, sum by (le, http_route) (rate("
        'http_server_request_duration_seconds_bucket{service="order-service", '
        'http_request_method="POST"}[$__rate_interval])))'
    )
    assert references(query) == {
        "http_server_request_duration_seconds_bucket": frozenset(
            {"service", "http_request_method", "le", "http_route"}
        )
    }


def test_functions_keywords_and_strings_are_not_series() -> None:
    query = (
        "(sum by (service, reason) (increase(reconciliation_flags_recorded_total[5m])) > 0) "
        'or (time() - max(process_start_time_seconds{job="prometheus"}) > 360) '
        "unless sum(x_total offset 5m)"
    )
    assert set(references(query)) == {
        "reconciliation_flags_recorded_total",
        "process_start_time_seconds",
        "x_total",
    }
    assert references(query)["process_start_time_seconds"] == {"job", "service", "reason"}


def test_label_values_reads_its_label() -> None:
    query = "label_values(http_server_request_duration_seconds_count, service)"
    assert references(query) == {"http_server_request_duration_seconds_count": {"service"}}


def test_consumers_merge_per_family() -> None:
    read = consumed(
        {
            "a.json": ["sum by (outcome) (rate(checkout_outcome_total[1m]))"],
            "b.yml": ['checkout_outcome_total{state="x"}', "rate(h_seconds_count[1m])"],
        }
    )
    assert read == {
        "checkout_outcome_total": Consumed(
            frozenset({"outcome", "state"}), frozenset({"a.json", "b.yml"})
        ),
        "h_seconds_count": Consumed(frozenset(), frozenset({"b.yml"})),
    }


def test_owed_is_what_consumers_read_and_scala_exposes() -> None:
    read = {
        "checkout_outcome_total": Consumed(frozenset({"outcome", "service"}), frozenset({"a"})),
        "db_seconds_bucket": Consumed(frozenset({"error_type", "le"}), frozenset({"a"})),
        "db_seconds_count": Consumed(frozenset({"db_operation"}), frozenset({"b"})),
        "jvm_memory_used_bytes": Consumed(frozenset(), frozenset({"a"})),
        "never_exposed": Consumed(frozenset(), frozenset({"a"})),
    }
    scala = {
        "checkout_outcome_total": MetricShape("counter", frozenset({"outcome", "x"}), ()),
        "db_seconds": MetricShape("histogram", frozenset({"error_type", "db_operation"}), ()),
        "jvm_memory_used_bytes": MetricShape("gauge", frozenset(), ()),
    }
    assert owed(read, scala) == {
        "checkout_outcome_total": Owed("counter", frozenset({"outcome"}), frozenset({"a"})),
        "db_seconds": Owed("histogram", frozenset({"db_operation"}), frozenset({"a", "b"})),
    }


def test_missing_names_absent_families_wrong_types_and_labels() -> None:
    owes = {
        "a_total": Owed("counter", frozenset({"outcome"}), frozenset({"d.json"})),
        "b": Owed("gauge", frozenset(), frozenset({"d.json"})),
        "c": Owed("histogram", frozenset(), frozenset({"d.json"})),
    }
    port = {
        "a_total": MetricShape("counter", frozenset(), ()),
        "b": MetricShape("counter", frozenset(), ()),
        "c": MetricShape("histogram", frozenset({"extra"}), ()),
    }
    assert missing(owes, port) == [
        "a_total: no label outcome",
        "b: a counter, the consumers read a gauge",
    ]
    assert missing(owes, {}) == [f"{n}: absent (read by d.json)" for n in ("a_total", "b", "c")]


def test_gluon_dashboards_read_the_journey_counters() -> None:
    if not (GLUON / "infra").is_dir():
        return  # the harness outside gluon: nothing to read
    read = consumers(GLUON)
    assert "checkout_outcome_total" in read
    assert "reconciliation_flags_recorded_total" in read
    assert any(
        c.endswith("reconciliation.yml")
        for c in read["reconciliation_flags_recorded_total"].consumers
    )

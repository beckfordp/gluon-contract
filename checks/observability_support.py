# SPDX-License-Identifier: MIT

"""Shared by the observability checks (`docs/behaviours.md`, kind observability): what a
dashboard, alert rule or the log pipeline reads, judged on the target's scrape and log.

Families appear once recorded, so these run after the service's functional checks in the
same session (the session harness; `_observability` modules sort after `_functional`).
Run alone, a family reads as absent.
"""

import json
from typing import Any

from gluon_contract.harness import Harness
from gluon_contract.http import request
from gluon_contract.metrics import metric_shapes

AFTER_TRAFFIC = "absent: it appears once recorded; run with the service's functional checks"


def assert_exposes(harness: Harness, name: str, kind: str, labels: frozenset[str]) -> None:
    """The family is in the scrape, of this type, carrying (at least) these label names."""
    shapes = metric_shapes(harness.scrape_metrics())
    assert name in shapes, f"{name} {AFTER_TRAFFIC}; exposed: {sorted(shapes)}"
    shape = shapes[name]
    assert shape.type == kind, f"{name} is a {shape.type}, the consumers read a {kind}"
    assert labels <= shape.labels, f"{name} lacks {sorted(labels - shape.labels)}"


def assert_logs_as_the_pipeline_reads(harness: Harness, traceparent: str) -> None:
    """Filebeat decodes lines starting `{"@timestamp"`; Kibana's saved search shows
    `level`, `message`, `logger_name`, `trace_id`, `span_id`. A request continuing
    `traceparent` makes a traced line (the health route, which every service serves)."""
    request(harness.base_url, "GET", "/health", headers={"traceparent": traceparent})
    lines = [line for line in harness.log_lines() if line.startswith("{")]
    decoded: list[dict[str, Any]] = [json.loads(line) for line in lines]
    assert decoded, "no JSON log lines"
    for line, fields in zip(lines, decoded, strict=True):
        assert line.startswith('{"@timestamp"'), f"Filebeat skips it: {line[:80]}"
        assert {"level", "message", "logger_name"} <= set(fields), line[:200]
    traced = [f for f in decoded if "trace_id" in f and "span_id" in f]
    assert traced, "no line carries trace_id and span_id"

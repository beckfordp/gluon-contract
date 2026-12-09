# SPDX-License-Identifier: MIT

"""What gluon's observability stack reads from a service (the observability kind of
behaviour, `docs/behaviours.md`): the metric families and label names its Grafana
dashboards and Prometheus alert rules query. Pure: query text in, references out; the
files are read by `consumers`, the only I/O.

A family is owed by a service when a consumer queries it and the Scala service exposes
it (its capture's `metrics.txt`): `owed`. Labels the scrape adds (`service`, `pod`, `job`,
`instance`; gluon `prometheus.yml` relabelling), histogram bucket bounds (`le`) and labels
present only after a failure (`error_type`) are never owed, nor are the JVM's runtime
families, which no other runtime can expose.
"""

import json
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from gluon_contract.metrics import MetricShape

DASHBOARDS = Path("infra/k8s/observability/config/grafana/dashboards")
"""The provisioned Grafana dashboards, under the gluon root."""
RULES = Path("infra/k8s/observability/config/rules")
"""The Prometheus alert rules, under the gluon root."""

SCRAPE_LABELS = frozenset({"service", "pod", "job", "instance", "le"})
"""Labels Prometheus adds or histograms carry: never a service's to expose."""
FAILURE_LABELS = frozenset({"error_type"})
"""Labels a series carries only once something failed: not owed by a healthy run."""
RUNTIME_PREFIXES = ("jvm_", "cats_effect_")
"""The JVM's and cats-effect's own families: Scala-only."""

_KEYWORDS = frozenset(
    {
        "by",
        "without",
        "on",
        "ignoring",
        "group_left",
        "group_right",
        "offset",
        "bool",
        "and",
        "or",
        "unless",
        "inf",
        "nan",
    }
)
_GROUPING = re.compile(r"\b(?:by|without|on|ignoring|group_left|group_right)\s*\(([^)]*)\)")
_MATCHER_LABEL = re.compile(r"([a-zA-Z_][a-zA-Z0-9_]*)\s*(?:=~|!~|!=|=)")
_LABEL_VALUES = re.compile(r"label_values\(\s*([a-zA-Z_:][a-zA-Z0-9_:]*)[^,)]*,\s*(\w+)\s*\)")
_HISTOGRAM_SERIES = re.compile(r"_(?:bucket|count|sum)$")


def family(series: str, exposed: Mapping[str, MetricShape]) -> str | None:
    """The family of `exposed` a queried series belongs to: itself (a gauge may end
    in `_count`, `payments_uncaptured_count`), else the histogram whose
    `_bucket`/`_count`/`_sum` series it is; None when the service exposes neither."""
    if series in exposed:
        return series
    stem = _HISTOGRAM_SERIES.sub("", series)
    shape = exposed.get(stem)
    return stem if shape is not None and shape.type == "histogram" else None


def references(query: str) -> dict[str, frozenset[str]]:
    """The series a PromQL query (or Grafana `label_values(...)`) reads, each with the
    label names the query uses: its own matchers, and the query's grouping labels.
    """
    found: dict[str, set[str]] = {}
    for metric, label in _LABEL_VALUES.findall(query):
        found.setdefault(metric, set()).add(label)
    text = re.sub(r'"(?:[^"\\]|\\.)*"', '""', _LABEL_VALUES.sub(" ", query))
    grouping = {
        label.strip() for group in _GROUPING.findall(text) for label in group.split(",")
    } - {""}
    text = _GROUPING.sub(" ", text)
    text = re.sub(r"\[[^\]]*\]", " ", text)
    text = re.sub(r"\$\{?[\w:]+\}?", " ", text)
    for match in re.finditer(
        r"(?<![\w.])(?:([a-zA-Z_:][a-zA-Z0-9_:]*)?\s*\{([^}]*)\}|([a-zA-Z_:][a-zA-Z0-9_:]*))",
        text,
    ):
        name = match[1] or match[3]
        matchers = match[2] or ""
        if not name or name in _KEYWORDS or name == "label_values":
            continue
        after = text[match.end() :].lstrip()
        if match[3] and after.startswith("("):
            continue  # a function
        found.setdefault(name, set()).update(_MATCHER_LABEL.findall(matchers))
    for labels in found.values():
        labels.update(grouping)
    return {name: frozenset(labels) for name, labels in found.items()}


def _expressions(document: object) -> Iterator[str]:
    """Every `expr`/`query` string in a dashboard or rules document."""
    if isinstance(document, dict):
        for key, value in document.items():
            if key in ("expr", "query") and isinstance(value, str):
                yield value
            else:
                yield from _expressions(value)
    elif isinstance(document, list):
        for item in document:
            yield from _expressions(item)


@dataclass(frozen=True, slots=True)
class Consumed:
    """A family some consumer queries: the labels its queries use, and who queries it."""

    labels: frozenset[str] = frozenset()
    consumers: frozenset[str] = field(default_factory=frozenset)


def consumed(queries: Mapping[str, list[str]]) -> dict[str, Consumed]:
    """Each series the queries read (by consumer path), merged across consumers."""
    out: dict[str, Consumed] = {}
    for consumer, texts in queries.items():
        for text in texts:
            for series, labels in references(text).items():
                was = out.get(series, Consumed())
                out[series] = Consumed(was.labels | labels, was.consumers | {consumer})
    return out


def consumers(gluon_root: Path) -> dict[str, Consumed]:
    """What the dashboards and alert rules under `gluon_root` read, by series."""
    queries: dict[str, list[str]] = {}
    for path in sorted((gluon_root / DASHBOARDS).rglob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        queries[str(path.relative_to(gluon_root))] = list(_expressions(document))
    for path in sorted((gluon_root / RULES).glob("*.yml")):
        document = yaml.safe_load(path.read_text(encoding="utf-8"))
        queries[str(path.relative_to(gluon_root))] = list(_expressions(document))
    return consumed(queries)


@dataclass(frozen=True, slots=True)
class Owed:
    """A family a port must expose: its type, the labels consumers need, who reads it."""

    type: str
    labels: frozenset[str]
    consumers: frozenset[str]


def owed(read: Mapping[str, Consumed], scala: Mapping[str, MetricShape]) -> dict[str, Owed]:
    """The families consumers read that the Scala service exposes, each with the
    consumers' labels the Scala service carries (scrape labels and runtime families
    excepted), merged across the series of a histogram."""
    out: dict[str, Owed] = {}
    for series, use in read.items():
        name = family(series, scala)
        if name is None or name.startswith(RUNTIME_PREFIXES):
            continue
        shape = scala[name]
        labels = (use.labels & shape.labels) - SCRAPE_LABELS - FAILURE_LABELS
        was = out.get(name, Owed(shape.type, frozenset(), frozenset()))
        out[name] = Owed(shape.type, was.labels | labels, was.consumers | use.consumers)
    return out


def missing(owes: Mapping[str, Owed], port: Mapping[str, MetricShape]) -> list[str]:
    """What the port's scrape lacks of what it owes: each a readable reason."""
    out: list[str] = []
    for name, want in sorted(owes.items()):
        got = port.get(name)
        if got is None:
            out.append(f"{name}: absent (read by {', '.join(sorted(want.consumers))})")
            continue
        if got.type != want.type:
            out.append(f"{name}: a {got.type}, the consumers read a {want.type}")
        lacking = want.labels - got.labels
        if lacking:
            out.append(f"{name}: no label {', '.join(sorted(lacking))}")
    return out

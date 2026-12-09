# Spec: observability kind of behaviour

## Why
Wire rows (byte sameness with Scala) proved mostly overkill. What does matter beyond the
front door is what gluon's observability stack reads directly: a dashboard panel or alert
that queries a metric no port exposes goes silently blank. That is a contract with a named
consumer, so it can be checked and kept honest.

## What
- New kind **observability** (`<PREFIX>-O<n>`, `### Observability`, modules
  `test_<short>_observability.py`). Each row has a `Consumer` cell citing gluon paths
  (backticked); `behaviours check` fails when a cited path no longer exists. In the bar.
- Metric rows: one per family a consumer (Grafana dashboards under
  `infra/k8s/observability/config/grafana/dashboards`, Prometheus rules under
  `.../config/rules`) queries **and** the Scala service exposes (capture `metrics.txt`):
  same type, and the consumers' label names the Scala service carries. Not owed: scrape
  labels (`service`, `pod`, `job`, `instance`, `le`), JVM/cats-effect runtime families,
  labels only present on failure (`error_type`).
- Log row per service: the fields Filebeat decodes and Kibana's saved search shows
  (`filebeat.yml`, `jobs/kibana-setup.yaml`): JSON lines beginning `{"@timestamp"`, with
  `level`, `message`, `logger_name`, and `trace_id`/`span_id` on a traced request's lines.
- A unit check that each service's metric rows are exactly what `owed()` computes from
  the consumers and the latest capture (drift either way fails).
- Reclassify: USER-W5 (outbox envelope) and USER-W6 (stored formats both implementations
  read) become functional; other wire rows stay (optional, out of the bar).
- Tally line gains `observability x/y`.

## Out of scope
Trace/span names (no consumer queries them), byte identity of metrics/logs (wire).
Rust port fixes happen in each port's own track.

# SPDX-License-Identifier: MIT

"""The catalogue's metric rows are exactly what gluon's dashboards and alert rules read
of what each Scala service exposes (`gluon_contract.observability.owed`): a consumer
edit that adds or drops a family fails here until `docs/behaviours.md` follows."""

import re
from pathlib import Path

import pytest

from gluon_contract.behaviours import parse
from gluon_contract.capture import capture_file
from gluon_contract.metrics import metric_shapes
from gluon_contract.observability import consumers, owed

REPO = Path(__file__).resolve().parents[2]
GLUON = REPO.parents[1]
_FAMILY = re.compile(r"^`([a-z_:][a-z0-9_:]*)`, an? (\w+)(?:, labelled (.*))?$")

CATALOGUE = parse((REPO / "docs" / "behaviours.md").read_text(encoding="utf-8"))
OBSERVED = sorted({b.service for b in CATALOGUE.behaviours if b.layer == "observability"})


@pytest.mark.parametrize("service", OBSERVED)
def test_metric_rows_are_the_owed_families(service: str) -> None:
    if not (GLUON / "infra").is_dir():
        pytest.skip("the harness outside gluon: no consumers to read")
    want = owed(
        consumers(GLUON),
        metric_shapes(capture_file("metrics.txt", service=service).read_text()),
    )
    rows = {}
    for b in CATALOGUE.of(service):
        found = _FAMILY.match(b.text) if b.layer == "observability" else None
        if found:
            labels = frozenset(re.findall(r"`(\w+)`", found[3] or ""))
            rows[found[1]] = (found[2], labels, frozenset(b.consumers))
    assert rows == {name: (w.type, w.labels, frozenset(w.consumers)) for name, w in want.items()}

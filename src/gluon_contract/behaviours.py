# SPDX-License-Identifier: MIT

"""The behaviour catalogue (`docs/behaviours.md`) and the checks that cite it (gluon
all-Rust prep P5, RPN-11 retro actions 1-3).

A service's section, `## <service> (<PREFIX>)`, holds four kinds of behaviour (gluon
all-Rust Stage A P0.2; observability 2026-12-09), classified in this order:
**observability** (`<PREFIX>-O<n>`, under `### Observability`: a metric, log or span
name or format that a named consumer in gluon reads directly — a dashboard, an alert
rule, the log pipeline; its `Consumer` cell cites each consumer's path), **docs**
(`<PREFIX>-D<n>`, under `### Docs`: documentation a person reads), **functional**
(`<PREFIX>-F<n>`, under `### Functional`: what a caller or consumer observes through the
service's interface), otherwise **wire** (`<PREFIX>-W<n>`, under `### Wire`: sameness
with the Scala service's bytes that nothing reads; out of the bar; each refines a
functional or docs id, or `—`). Every row says what reaches it, or `none yet — <the
later item that makes it reachable>`. A check judges one kind; a module named for a
kind (`test_<short>_functional`, `_docs`, `_observability`, `_wire`) holds checks of
that kind only.

A check cites the rows it judges with `@pytest.mark.behaviour("<id>", ...)`. The
citations are read with `ast`, so nothing is imported. `problems` is what CI holds the
catalogue and the checks to; `tally` counts behaviours met, per layer, from a check
run's `pytest -rA` output (what gluon `bin/verify-port` prints beside the check counts).

An acceptance scenario cites the functional rows it exercises with a tag, `@CART-F3`, on
the scenario or its feature (gluon all-Rust session: acceptance first). Given a
Playwright JSON report of a run against the port, `tally` counts those scenarios beside
the checks; without one they count for nothing, so a run against another implementation
never meets a port's rows.
"""

import ast
import json
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gluon_contract.check_markers import module_services

BEHAVIOUR_MARKER = (
    "behaviour(*ids): the docs/behaviours.md rows this check judges (gluon all-Rust prep P5)"
)

NONE_YET = "none yet"
NO_REFINES = "—"

_SECTION = re.compile(r"^## (\S+) \(([A-Z]+)\)\s*$")
_LAYER = re.compile(r"^### (Functional|Docs|Observability|Wire)\b")
_ID = re.compile(r"^([A-Z]+)-([FDOW])(\d+)$")
_TAG = re.compile(r"@([A-Z]+-[FDOW]\d+)\b")
KINDS = {"F": "functional", "D": "docs", "O": "observability", "W": "wire"}
"""Each id letter's kind, in catalogue order."""
_MODULE_KIND = re.compile(r"_(functional|docs|observability|wire)$")
_PATH = re.compile(r"`([\w.-]+(?:/[\w.-]+)+)`")
_KEYWORD = re.compile(r"^(Feature|Scenario Outline|Scenario|Background|Examples):\s*(.*)$")
_OUTCOME = re.compile(r"^(PASSED|FAILED|ERROR) checks/(test_\w+)\.py::(\w+)", re.MULTILINE)


@dataclass(frozen=True, slots=True)
class Behaviour:
    """One catalogue row."""

    id: str
    service: str
    layer: str
    """Its kind: `functional`, `docs`, `observability` or `wire`."""
    text: str
    refines: str | None
    """For a wire row, the functional or docs id it refines (None when it stands alone)."""
    reachable_via: str
    consumers: tuple[str, ...] = ()
    """For an observability row, the gluon paths of what reads it."""

    @property
    def reachable(self) -> bool:
        """False for a `none yet` row: nothing drives it yet, so nothing may cite it."""
        return not self.reachable_via.lower().startswith(NONE_YET)


@dataclass(frozen=True, slots=True)
class Catalogue:
    """The parsed catalogue: its rows, each service's prefix, and what was malformed."""

    behaviours: tuple[Behaviour, ...]
    prefixes: Mapping[str, str]
    problems: tuple[str, ...]

    def of(self, service: str) -> tuple[Behaviour, ...]:
        """The rows of one service, in catalogue order."""
        return tuple(b for b in self.behaviours if b.service == service)

    def by_id(self) -> dict[str, Behaviour]:
        return {b.id: b for b in self.behaviours}


def parse(text: str) -> Catalogue:
    """Reads `docs/behaviours.md`: rows are table lines whose first cell is an id."""
    behaviours: list[Behaviour] = []
    prefixes: dict[str, str] = {}
    problems: list[str] = []
    service: str | None = None
    layer: str | None = None
    columns: list[str] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if section := _SECTION.match(line):
            service, layer, columns = section[1], None, []
            prefixes[service] = section[2]
            continue
        if line.startswith("## "):
            service, layer, columns = None, None, []
            continue
        if heading := _LAYER.match(line):
            layer = heading[1].lower()
            continue
        if not line.startswith("|") or service is None:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and cells[0] == "Id":
            columns = [cell.lower() for cell in cells]
            continue
        if not cells or not _ID.match(cells[0]):
            continue
        row = dict(zip(columns, cells, strict=False))
        found = _row(row, service, prefixes[service], layer, f"line {number}")
        if isinstance(found, Behaviour):
            behaviours.append(found)
        else:
            problems.extend(found)
    return Catalogue(tuple(behaviours), prefixes, tuple(problems + _cross(behaviours)))


def _row(
    row: Mapping[str, str], service: str, prefix: str, layer: str | None, where: str
) -> Behaviour | list[str]:
    id_ = row["id"]
    match = _ID.match(id_)
    assert match is not None
    problems = []
    if match[1] != prefix:
        problems.append(f"{where}: {id_} is in {service}'s section, whose prefix is {prefix}")
    wanted = KINDS[match[2]]
    if layer != wanted:
        problems.append(f"{where}: {id_} is a {wanted} id under {layer or 'no'} layer heading")
    reachable = row.get("reachable via", "")
    if not reachable:
        problems.append(f"{where}: {id_} has no 'Reachable via' (a route or topic, or none yet)")
    elif reachable.lower().startswith(NONE_YET) and len(reachable) <= len(NONE_YET) + 3:
        problems.append(f"{where}: {id_} is none yet without the item that makes it reachable")
    if not row.get("behaviour"):
        problems.append(f"{where}: {id_} has no behaviour")
    if not row.get("source"):
        problems.append(f"{where}: {id_} has no source")
    refines = row.get("refines", NO_REFINES).strip("`") if wanted == "wire" else None
    consumers = tuple(_PATH.findall(row.get("consumer", "")))
    if wanted == "observability" and not consumers:
        problems.append(f"{where}: {id_} cites no consumer path (an observability row needs one)")
    if problems:
        return problems
    return Behaviour(
        id_,
        service,
        wanted,
        row["behaviour"],
        None if refines in (None, NO_REFINES, "") else refines,
        reachable,
        consumers,
    )


def _cross(behaviours: Sequence[Behaviour]) -> list[str]:
    """Ids unique; a wire row refines a functional or docs row of its own service."""
    problems = []
    seen: set[str] = set()
    for b in behaviours:
        if b.id in seen:
            problems.append(f"{b.id} is catalogued twice")
        seen.add(b.id)
    by_id = {b.id: b for b in behaviours}
    for b in behaviours:
        if b.refines is None:
            continue
        target = by_id.get(b.refines)
        if target is None or target.layer == "wire" or target.service != b.service:
            problems.append(
                f"{b.id} refines {b.refines}, not a functional or docs row of {b.service}"
            )
    return problems


def consumer_problems(catalogue: Catalogue, gluon_root: Path) -> list[str]:
    """An observability row stands while what reads it does: each consumer path exists
    under `gluon_root` (when the harness sits in gluon; elsewhere nothing to hold)."""
    if not (gluon_root / "infra").is_dir():
        return []
    return [
        f"{b.id} cites consumer {path}, which gluon doesn't have: the row is wire now"
        for b in catalogue.behaviours
        for path in b.consumers
        if not (gluon_root / path).exists()
    ]


@dataclass(frozen=True, slots=True)
class Check:
    """One check function and the ids it cites."""

    module: str
    """`test_notification_rest`."""
    name: str
    services: tuple[str, ...]
    cites: tuple[str, ...]


def checks(sources: Mapping[str, str]) -> tuple[Check, ...]:
    """Every module-level `test_*` function of the check modules (by name, source given)."""
    found = []
    for module, source in sorted(sources.items()):
        services = module_services(source) or ()
        for node in ast.parse(source).body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                cites = tuple(id_ for marker in node.decorator_list for id_ in _cited(marker))
                found.append(Check(module, node.name, services, cites))
    return tuple(found)


def _cited(node: ast.expr) -> list[str]:
    """The ids of a `@pytest.mark.behaviour(...)` decorator; [] for any other."""
    if not (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "behaviour"
    ):
        return []
    return [
        arg.value if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else "<?>"
        for arg in node.args
    ]


def problems(catalogue: Catalogue, found: Sequence[Check]) -> list[str]:
    """What CI rejects: a malformed catalogue, a citation of an unknown, unreachable or
    other service's row, a check citing more than one kind, a kind-named module citing
    another kind, and an uncited check of a catalogued service."""
    out = list(catalogue.problems)
    by_id = catalogue.by_id()
    catalogued = {b.service for b in catalogue.behaviours}
    for check in found:
        where = f"{check.module}.py::{check.name}"
        for id_ in check.cites:
            behaviour = by_id.get(id_)
            if behaviour is None:
                out.append(f"{where} cites {id_}, which docs/behaviours.md doesn't catalogue")
            elif not behaviour.reachable:
                out.append(f"{where} cites {id_}, which is {behaviour.reachable_via!r}")
            elif behaviour.service not in check.services:
                out.append(f"{where} cites {id_}, a {behaviour.service} behaviour")
        if not check.cites and catalogued & set(check.services):
            out.append(f"{where} judges a catalogued service but cites no behaviour")
        out.extend(_kind_problems(where, check, by_id))
    return out


def _kind_problems(where: str, check: Check, by_id: Mapping[str, Behaviour]) -> list[str]:
    """A check judges one kind; in a module named for a kind, that one."""
    kinds = {by_id[id_].layer for id_ in check.cites if id_ in by_id}
    ordered = [k for k in KINDS.values() if k in kinds]
    if len(ordered) > 1:
        return [f"{where} cites {' and '.join(ordered)} rows: a check judges one kind"]
    module_kind = _MODULE_KIND.search(check.module)
    if ordered and module_kind and ordered[0] != module_kind[1]:
        return [f"{where} is in a {module_kind[1]} module but cites a {ordered[0]} row"]
    return []


@dataclass(frozen=True, slots=True)
class Scenario:
    """One acceptance scenario (an outline counts once) and the ids its tags cite."""

    feature: str
    """`us-02-cart.feature`."""
    title: str
    cites: tuple[str, ...]


def scenarios(features: Mapping[str, str]) -> tuple[Scenario, ...]:
    """Every scenario of the feature files (by name, text given), with its own and its
    feature's behaviour tags."""
    found = []
    for feature, text in sorted(features.items()):
        feature_tags: list[str] = []
        pending: list[str] = []
        for raw in text.splitlines():
            line = raw.strip()
            if line.startswith("@"):
                pending.extend(_TAG.findall(line))
                continue
            keyword = _KEYWORD.match(line)
            if keyword is None:
                continue
            if keyword[1] == "Feature":
                feature_tags = pending
            elif keyword[1].startswith("Scenario"):
                found.append(Scenario(feature, keyword[2], tuple(feature_tags + pending)))
            pending = []
    return tuple(found)


def scenario_problems(catalogue: Catalogue, found: Sequence[Scenario]) -> list[str]:
    """A scenario may cite only reachable functional rows: it observes what a caller
    sees, not bytes."""
    out = []
    by_id = catalogue.by_id()
    for scenario in found:
        where = f"{scenario.feature}: {scenario.title}"
        for id_ in scenario.cites:
            behaviour = by_id.get(id_)
            if behaviour is None:
                out.append(f"{where} cites {id_}, which docs/behaviours.md doesn't catalogue")
            elif not behaviour.reachable:
                out.append(f"{where} cites {id_}, which is {behaviour.reachable_via!r}")
            elif behaviour.layer != "functional":
                out.append(
                    f"{where} cites {id_}, a {behaviour.layer} row: a scenario judges "
                    "functional rows only"
                )
    return out


def acceptance_outcomes(report: str) -> dict[str, list[bool]]:
    """Per cited id, whether each test tagged with it passed, from a Playwright JSON
    report (`playwright test --reporter=json`); an outline's rows are a test each."""
    outcomes: dict[str, list[bool]] = {}

    def walk(suite: dict[str, Any]) -> None:
        for spec in suite.get("specs", []):
            ids = [tag for tag in spec.get("tags", []) if _ID.match(tag)]
            for test in spec.get("tests", []):
                for id_ in ids:
                    outcomes.setdefault(id_, []).append(test.get("status") == "expected")
        for child in suite.get("suites", []):
            walk(child)

    for suite in json.loads(report).get("suites", []):
        walk(suite)
    return outcomes


@dataclass(frozen=True, slots=True)
class Tally:
    """Behaviours met per kind, in one service's check run."""

    functional: tuple[int, int]
    docs: tuple[int, int]
    observability: tuple[int, int]
    wire: tuple[int, int]
    unreachable: int
    unmet_functional: tuple[str, ...]

    def line(self) -> str:
        f, d, o, w = self.functional, self.docs, self.observability, self.wire
        return (
            f"functional {f[0]}/{f[1]}, docs {d[0]}/{d[1]}, observability {o[0]}/{o[1]}, "
            f"wire {w[0]}/{w[1]} (out of the bar), not reachable yet {self.unreachable}"
        )


def tally(
    catalogue: Catalogue,
    found: Sequence[Check],
    service: str,
    log: str,
    acceptance: Mapping[str, Sequence[bool]] | None = None,
) -> Tally:
    """A reachable row is met when a check or a scenario of the given acceptance run
    cites it, and every citing check and scenario ran and passed (each of a parametrized
    check's cases, each of an outline's rows)."""
    outcomes: dict[tuple[str, str], bool] = {}
    for outcome, module, test in _OUTCOME.findall(log):
        key = (module, test)
        outcomes[key] = outcomes.get(key, True) and outcome == "PASSED"
    citing: dict[str, list[bool]] = {}
    for check in found:
        for id_ in check.cites:
            citing.setdefault(id_, []).append(outcomes.get((check.module, check.name), False))
    for id_, passed in (acceptance or {}).items():
        citing.setdefault(id_, []).extend(passed)
    rows = catalogue.of(service)
    reachable = [b for b in rows if b.reachable]

    def met(b: Behaviour) -> bool:
        return bool(citing.get(b.id)) and all(citing[b.id])

    def count(layer: str) -> tuple[int, int]:
        layered = [b for b in reachable if b.layer == layer]
        return sum(map(met, layered)), len(layered)

    unmet = tuple(b.id for b in reachable if b.layer == "functional" and not met(b))
    return Tally(
        count("functional"),
        count("docs"),
        count("observability"),
        count("wire"),
        len(rows) - len(reachable),
        unmet,
    )


def load(repo: Path) -> tuple[Catalogue, tuple[Check, ...]]:
    """The repo's catalogue and every check under `checks/`."""
    catalogue = parse((repo / "docs" / "behaviours.md").read_text(encoding="utf-8"))
    sources = {
        path.stem: path.read_text(encoding="utf-8")
        for path in sorted((repo / "checks").glob("test_*.py"))
    }
    return catalogue, checks(sources)


def load_scenarios(features: Path) -> tuple[Scenario, ...]:
    """The scenarios of every `*.feature` under `features` (none when it's absent)."""
    texts = {path.name: path.read_text(encoding="utf-8") for path in features.glob("*.feature")}
    return scenarios(texts)


def main(argv: Sequence[str]) -> int:
    """`tally SERVICE LOG [REPORT]`: one line per layer from a check run's output and,
    given one, a Playwright JSON report of an acceptance run against the port (nothing
    for a service without catalogued rows); `check`: the problems CI rejects, including
    the acceptance suite's tags when it sits beside this repo (gluon `tests/acceptance`)."""
    repo = Path(__file__).resolve().parents[2]
    catalogue, found = load(repo)
    if len(argv) in (3, 4) and argv[0] == "tally":
        if not catalogue.of(argv[1]):
            return 0
        acceptance = (
            acceptance_outcomes(Path(argv[3]).read_text(encoding="utf-8"))
            if len(argv) == 4
            else None
        )
        log = Path(argv[2]).read_text(encoding="utf-8")
        result = tally(catalogue, found, argv[1], log, acceptance)
        print(result.line())
        if result.unmet_functional:
            print("functional not met: " + ", ".join(result.unmet_functional))
        return 0
    if argv == ["check"]:
        features = repo.parent / "acceptance" / "features"
        found_problems = (
            problems(catalogue, found)
            + scenario_problems(catalogue, load_scenarios(features))
            + consumer_problems(catalogue, repo.parents[1])
        )
        print("\n".join(found_problems) or "behaviour catalogue OK")
        return 1 if found_problems else 0
    print(
        "usage: python -m gluon_contract.behaviours tally SERVICE LOG [REPORT] | check",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

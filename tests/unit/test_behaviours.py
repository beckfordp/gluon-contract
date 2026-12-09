# SPDX-License-Identifier: MIT

"""The behaviour catalogue and the checks' citations of it (gluon all-Rust prep P5)."""

import json
from pathlib import Path

import pytest

from gluon_contract.behaviours import (
    Check,
    Scenario,
    acceptance_outcomes,
    checks,
    consumer_problems,
    load,
    load_scenarios,
    main,
    parse,
    problems,
    scenario_problems,
    scenarios,
    tally,
)

REPO = Path(__file__).resolve().parents[2]

CATALOGUE = """\
# Behaviours

## cart-service (CART)

### Functional

#### `/cart`

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| CART-F1 | adding an item shows it | us-02 | `POST /cart/items`, us-02 "I add it" | us-02 |
| CART-F2 | an expired cart is emptied | Scala CartSuite | none yet — CART-9 adds the clock | — |
| CART-F3 | removing an item drops it | us-02 | `DELETE /cart/items/{id}` | acceptance |

### Docs

| Id | Behaviour | Source | Reachable via | Met by |
|---|---|---|---|---|
| CART-D1 | Swagger UI at `/docs/` loads its spec | Stage A | `GET /docs/` | checks |

### Wire

| Id | Behaviour | Refines | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| CART-W1 | the cart's JSON fields in order | CART-F1 | capture | `GET /cart` | checks |
| CART-W2 | `cart_requests_total` counts requests | — | capture | `GET /cart` | checks |
| CART-W3 | the OpenAPI spec is Scala's | CART-D1 | capture | `GET /docs/docs.yaml` | — |

## user-service

Not catalogued.
"""

SOURCES = {
    "test_cart_rest": """
import pytest
pytestmark = pytest.mark.service("cart-service")

@pytest.mark.behaviour("CART-F1")
def test_add(harness):
    pass

@pytest.mark.behaviour("CART-W1")
def test_add_bytes(harness):
    pass

@pytest.mark.behaviour("CART-F3")
@pytest.mark.parametrize("item", [1, 2])
def test_remove(harness, item):
    pass

@pytest.mark.behaviour("CART-W2")
def test_metric(harness):
    pass
""",
}


def test_rows_are_read_per_service_and_layer() -> None:
    catalogue = parse(CATALOGUE)
    assert catalogue.problems == ()
    assert [(b.id, b.layer, b.refines, b.reachable) for b in catalogue.of("cart-service")] == [
        ("CART-F1", "functional", None, True),
        ("CART-F2", "functional", None, False),
        ("CART-F3", "functional", None, True),
        ("CART-D1", "docs", None, True),
        ("CART-W1", "wire", "CART-F1", True),
        ("CART-W2", "wire", None, True),
        ("CART-W3", "wire", "CART-D1", True),
    ]
    assert catalogue.of("user-service") == ()


def test_checks_and_their_citations_are_read_without_importing() -> None:
    assert checks(SOURCES) == (
        Check("test_cart_rest", "test_add", ("cart-service",), ("CART-F1",)),
        Check("test_cart_rest", "test_add_bytes", ("cart-service",), ("CART-W1",)),
        Check("test_cart_rest", "test_remove", ("cart-service",), ("CART-F3",)),
        Check("test_cart_rest", "test_metric", ("cart-service",), ("CART-W2",)),
    )


@pytest.mark.parametrize(
    ("edit", "problem"),
    [
        (("CART-F3 |", "CART-F1 |"), "CART-F1 is catalogued twice"),
        (("| CART-F1 | adding", "| CAR-F9 | adding"), "whose prefix is CART"),
        (("| CART-W2 |", "| CART-F9 |"), "CART-F9 is a functional id under wire layer heading"),
        (("| CART-F1 | capture", "| CART-F9 | capture"), "CART-W1 refines CART-F9"),
        (("| CART-F1 | capture", "| CART-W2 | capture"), "not a functional or docs row"),
        (("| CART-D1 | Swagger", "| CART-F9 | Swagger"), "CART-F9 is a functional id under docs"),
        (("none yet — CART-9 adds the clock", "none yet"), "without the item"),
        (("| Scala CartSuite |", "| |"), "CART-F2 has no source"),
    ],
)
def test_a_malformed_catalogue_is_a_problem(edit: tuple[str, str], problem: str) -> None:
    catalogue = parse(CATALOGUE.replace(*edit, 1))
    assert any(problem in p for p in catalogue.problems), catalogue.problems


@pytest.mark.parametrize(
    ("cites", "problem"),
    [
        ('"CART-F9"', "cites CART-F9, which docs/behaviours.md doesn't catalogue"),
        ('"CART-F2"', "cites CART-F2, which is 'none yet — CART-9 adds the clock'"),
        ("", "judges a catalogued service but cites no behaviour"),
    ],
)
def test_a_bad_citation_is_a_problem(cites: str, problem: str) -> None:
    source = SOURCES["test_cart_rest"].replace('"CART-W2"', cites)
    found = checks({"test_cart_rest": source})
    assert [p for p in problems(parse(CATALOGUE), found)] == [
        f"test_cart_rest.py::test_metric {problem}"
    ]


def test_citing_another_services_row_is_a_problem() -> None:
    found = (Check("test_user_rest", "test_x", ("user-service",), ("CART-F1",)),)
    assert problems(parse(CATALOGUE), found) == [
        "test_user_rest.py::test_x cites CART-F1, a cart-service behaviour"
    ]


def test_a_check_citing_two_kinds_is_a_problem() -> None:
    found = (Check("test_cart_rest", "test_x", ("cart-service",), ("CART-F1", "CART-W1")),)
    assert problems(parse(CATALOGUE), found) == [
        "test_cart_rest.py::test_x cites functional and wire rows: a check judges one kind"
    ]


@pytest.mark.parametrize(
    ("module", "cites", "problem"),
    [
        ("test_cart_functional", ("CART-F1",), None),
        ("test_cart_docs", ("CART-D1",), None),
        ("test_cart_wire", ("CART-W1",), None),
        ("test_cart_functional", ("CART-W1",), "a functional module but cites a wire row"),
        ("test_cart_docs", ("CART-F1",), "a docs module but cites a functional row"),
        ("test_cart_rest", ("CART-W1",), None),
    ],
)
def test_a_module_named_for_a_kind_cites_only_that_kind(
    module: str, cites: tuple[str, ...], problem: str | None
) -> None:
    found = (Check(module, "test_x", ("cart-service",), cites),)
    want = [f"{module}.py::test_x is in {problem}"] if problem else []
    assert problems(parse(CATALOGUE), found) == want


def test_an_uncatalogued_services_checks_need_not_cite() -> None:
    found = (Check("test_user_rest", "test_x", ("user-service",), ()),)
    assert problems(parse(CATALOGUE), found) == []


LOG = """\
PASSED checks/test_cart_rest.py::test_add
PASSED checks/test_cart_rest.py::test_add_bytes
PASSED checks/test_cart_rest.py::test_remove[1]
FAILED checks/test_cart_rest.py::test_remove[2] - assert 1 == 2
PASSED checks/test_cart_rest.py::test_metric
"""


def test_a_behaviour_is_met_when_every_check_citing_it_passed() -> None:
    result = tally(parse(CATALOGUE), checks(SOURCES), "cart-service", LOG)
    assert result.functional == (1, 2)  # F3: one case of test_remove failed
    assert result.docs == (0, 1)
    assert result.wire == (2, 3)
    assert result.unreachable == 1
    assert result.unmet_functional == ("CART-F3",)
    assert result.line() == (
        "functional 1/2, docs 0/1, observability 0/0, wire 2/3 (out of the bar), "
        "not reachable yet 1"
    )


def test_a_check_that_did_not_run_meets_nothing() -> None:
    log = "PASSED checks/test_cart_rest.py::test_add\n"
    result = tally(parse(CATALOGUE), checks(SOURCES), "cart-service", log)
    assert result.functional == (1, 2)
    assert result.wire == (0, 3)


FEATURE = """\
@CART-F3
Feature: Add to cart (US-2)

  Background:
    Given a product is in stock

  @US-2.1 @CART-F1
  Scenario: Adding a product puts it in my cart
    When I add it

  Scenario Outline: Removing <what>
    When I remove <what>

    @CART-W1
    Examples:
      | what |
      | it   |
"""


def test_a_scenario_cites_its_own_and_its_features_tags() -> None:
    assert scenarios({"us-02-cart.feature": FEATURE}) == (
        Scenario(
            "us-02-cart.feature", "Adding a product puts it in my cart", ("CART-F3", "CART-F1")
        ),
        Scenario("us-02-cart.feature", "Removing <what>", ("CART-F3",)),
    )


@pytest.mark.parametrize(
    ("tag", "problem"),
    [
        ("@CART-F9", "cites CART-F9, which docs/behaviours.md doesn't catalogue"),
        ("@CART-F2", "cites CART-F2, which is 'none yet — CART-9 adds the clock'"),
        ("@CART-W1", "cites CART-W1, a wire row: a scenario judges functional rows only"),
        ("@CART-D1", "cites CART-D1, a docs row: a scenario judges functional rows only"),
    ],
)
def test_a_bad_scenario_tag_is_a_problem(tag: str, problem: str) -> None:
    found = scenarios({"us-02-cart.feature": FEATURE.replace("@CART-F1", tag)})
    assert scenario_problems(parse(CATALOGUE), found) == [
        f"us-02-cart.feature: Adding a product puts it in my cart {problem}"
    ]


def _report(*specs: tuple[list[str], list[str]]) -> str:
    """A Playwright JSON report: one spec per (tags, test statuses), nested as bddgen's."""
    return json.dumps(
        {
            "suites": [
                {
                    "title": "us-02-cart.feature.spec.js",
                    "specs": [],
                    "suites": [
                        {
                            "title": "Add to cart (US-2)",
                            "specs": [
                                {"tags": tags, "tests": [{"status": s} for s in statuses]}
                                for tags, statuses in specs
                            ],
                        }
                    ],
                }
            ]
        }
    )


def test_acceptance_outcomes_are_read_per_cited_id() -> None:
    report = _report(
        (["US-2.1", "CART-F1"], ["expected"]), (["CART-F3"], ["expected", "unexpected"])
    )
    assert acceptance_outcomes(report) == {"CART-F1": [True], "CART-F3": [True, False]}


def test_a_passed_scenario_meets_a_row_no_check_cites() -> None:
    log = "PASSED checks/test_cart_rest.py::test_add\n"
    report = _report((["CART-F1"], ["expected"]), (["CART-F3"], ["expected", "expected"]))
    result = tally(parse(CATALOGUE), (), "cart-service", log, acceptance_outcomes(report))
    assert result.functional == (2, 2)
    assert result.wire == (0, 3)


@pytest.mark.parametrize("status", ["unexpected", "skipped", "flaky"])
def test_a_scenario_that_did_not_pass_fails_the_rows_it_cites(status: str) -> None:
    report = _report((["CART-F1"], [status]))
    result = tally(
        parse(CATALOGUE), checks(SOURCES), "cart-service", LOG, acceptance_outcomes(report)
    )
    assert "CART-F1" in result.unmet_functional  # test_add passed, the scenario didn't


def test_without_a_report_scenarios_count_for_nothing() -> None:
    result = tally(parse(CATALOGUE), (), "cart-service", "")
    assert result.functional == (0, 2)


def test_the_catalogue_and_the_checks_agree() -> None:
    """docs/behaviours.md is well formed and every check cites only what it catalogues."""
    catalogue, found = load(REPO)
    assert problems(catalogue, found) == []
    assert catalogue.of("notification-service")
    assert catalogue.of("user-service")


def test_the_acceptance_suites_tags_agree_with_the_catalogue() -> None:
    """gluon's `tests/acceptance` beside this repo; nothing to hold when it's absent."""
    features = REPO.parent / "acceptance" / "features"
    if not features.is_dir():
        pytest.skip("no gluon tests/acceptance beside this repo")
    assert scenario_problems(load(REPO)[0], load_scenarios(features)) == []


def test_the_cli_tallies_a_run_and_checks_the_catalogue(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "contract.log"
    log.write_text("")
    assert main(["tally", "notification-service", str(log)]) == 0
    assert capsys.readouterr().out.startswith("functional 0/")
    assert main(["tally", "shipping-service", str(log)]) == 0
    assert capsys.readouterr().out == ""
    report = tmp_path / "results.json"
    report.write_text(_report((["NOTIF-F16"], ["expected"])))
    log.write_text(  # its check, green
        "PASSED checks/test_notification_order_events_functional.py"
        "::test_an_order_confirmed_sends_the_confirmation\n"
    )
    assert main(["tally", "notification-service", str(log), str(report)]) == 0
    assert capsys.readouterr().out.startswith("functional 1/")
    assert main(["check"]) == 0
    assert main([]) == 2


OBSERVED = """\
## cart-service (CART)

### Observability

| Id | Behaviour | Consumer | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| CART-O1 | `cart_operations_total` | `dash/a.json`, `rules/r.yml` | capture | traffic | checks |
| CART-O2 | logs | none | capture | any request | checks |
"""


def test_an_observability_row_cites_its_consumers() -> None:
    catalogue = parse(OBSERVED)
    (row,) = catalogue.behaviours
    assert row.layer == "observability"
    assert row.consumers == ("dash/a.json", "rules/r.yml")
    assert any("CART-O2 cites no consumer path" in p for p in catalogue.problems)


def test_a_consumer_path_gluon_lacks_is_a_problem(tmp_path: Path) -> None:
    (tmp_path / "infra").mkdir()
    (tmp_path / "dash").mkdir()
    (tmp_path / "dash" / "a.json").write_text("{}")
    found = consumer_problems(parse(OBSERVED), tmp_path)
    assert found == [
        "CART-O1 cites consumer rules/r.yml, which gluon doesn't have: the row is wire now"
    ]


def test_consumers_are_not_held_outside_gluon(tmp_path: Path) -> None:
    assert consumer_problems(parse(OBSERVED), tmp_path) == []


def test_an_observability_module_holds_observability_checks_only() -> None:
    source = (
        "import pytest\npytestmark = pytest.mark.service('cart-service')\n"
        "@pytest.mark.behaviour('CART-F1')\ndef test_x(): pass\n"
    )
    found = problems(parse(CATALOGUE), checks({"test_cart_observability": source}))
    assert found == [
        "test_cart_observability.py::test_x is in a observability module but cites a functional row"
    ]

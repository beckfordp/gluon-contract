# SPDX-License-Identifier: MIT

"""The behaviour catalogue and the checks' citations of it (gluon all-Rust prep P5)."""

from pathlib import Path

import pytest

from gluon_contract.behaviours import Check, checks, load, main, parse, problems, tally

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

### Wire

| Id | Behaviour | Refines | Source | Reachable via | Met by |
|---|---|---|---|---|---|
| CART-W1 | the cart's JSON fields in order | CART-F1 | capture | `GET /cart` | checks |
| CART-W2 | `cart_requests_total` counts requests | — | capture | `GET /cart` | checks |

## user-service

Not catalogued.
"""

SOURCES = {
    "test_cart_rest": """
import pytest
pytestmark = pytest.mark.service("cart-service")

@pytest.mark.behaviour("CART-F1", "CART-W1")
def test_add(harness):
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
        ("CART-W1", "wire", "CART-F1", True),
        ("CART-W2", "wire", None, True),
    ]
    assert catalogue.of("user-service") == ()


def test_checks_and_their_citations_are_read_without_importing() -> None:
    assert checks(SOURCES) == (
        Check("test_cart_rest", "test_add", ("cart-service",), ("CART-F1", "CART-W1")),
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
        (("| CART-F1 | capture", "| CART-W2 | capture"), "not a functional row of cart-service"),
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


def test_an_uncatalogued_services_checks_need_not_cite() -> None:
    found = (Check("test_user_rest", "test_x", ("user-service",), ()),)
    assert problems(parse(CATALOGUE), found) == []


LOG = """\
PASSED checks/test_cart_rest.py::test_add
PASSED checks/test_cart_rest.py::test_remove[1]
FAILED checks/test_cart_rest.py::test_remove[2] - assert 1 == 2
PASSED checks/test_cart_rest.py::test_metric
"""


def test_a_behaviour_is_met_when_every_check_citing_it_passed() -> None:
    result = tally(parse(CATALOGUE), checks(SOURCES), "cart-service", LOG)
    assert result.functional == (1, 2)  # F3: one case of test_remove failed
    assert result.wire == (2, 2)
    assert result.unreachable == 1
    assert result.unmet_functional == ("CART-F3",)
    assert result.line() == (
        "functional 1/2, wire 2/2 (not this session's bar), not reachable yet 1"
    )


def test_a_check_that_did_not_run_meets_nothing() -> None:
    log = "PASSED checks/test_cart_rest.py::test_add\n"
    result = tally(parse(CATALOGUE), checks(SOURCES), "cart-service", log)
    assert result.functional == (1, 2)
    assert result.wire == (1, 2)


def test_the_catalogue_and_the_checks_agree() -> None:
    """docs/behaviours.md is well formed and every check cites only what it catalogues."""
    catalogue, found = load(REPO)
    assert problems(catalogue, found) == []
    assert catalogue.of("notification-service")


def test_the_cli_tallies_a_run_and_checks_the_catalogue(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    log = tmp_path / "contract.log"
    log.write_text("")
    assert main(["tally", "notification-service", str(log)]) == 0
    assert capsys.readouterr().out.startswith("functional 0/")
    assert main(["tally", "user-service", str(log)]) == 0
    assert capsys.readouterr().out == ""
    assert main(["check"]) == 0
    assert main([]) == 2

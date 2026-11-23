# SPDX-License-Identifier: MIT

"""`contracts/`: Scala-generated artifacts and captures, each with its provenance (spec FR9).

Layout: contracts/<service>/<capture>/ with a PROVENANCE.md in every capture
directory (who ran what, where, the user-service commit). Files directly under
contracts/<service>/, such as CAPTURE.md, are instructions, not captures.
"""

import re
from pathlib import Path

import pytest

from gluon_contract.contracts import (
    CONTRACTS_ROOT,
    ContractsError,
    capture_dirs,
    latest_capture,
    services,
)


def capture(root: Path, service: str, name: str, *, provenance: bool = True) -> Path:
    """A capture directory, with or without its PROVENANCE.md."""
    directory = root / service / name
    directory.mkdir(parents=True)
    if provenance:
        (directory / "PROVENANCE.md").write_text("captured on the laptop\n", encoding="utf-8")
    return directory


def test_capture_directories_are_listed_oldest_first(tmp_path: Path) -> None:
    """Dated names sort in capture order; files beside them are not captures."""
    newer = capture(tmp_path, "user-service", "20261110")
    older = capture(tmp_path, "user-service", "20261109")
    (tmp_path / "user-service" / "CAPTURE.md").write_text("commands\n", encoding="utf-8")
    assert capture_dirs(tmp_path, "user-service") == [older, newer]


def test_hidden_directories_are_not_captures(tmp_path: Path) -> None:
    """An editor's folder (`.idea/`) beside the captures is neither a capture nor a service."""
    dated = capture(tmp_path, "user-service", "20261109")
    capture(tmp_path, "user-service", ".idea", provenance=False)
    capture(tmp_path, ".idea", "codeStyles", provenance=False)
    assert capture_dirs(tmp_path, "user-service") == [dated]
    assert services(tmp_path) == ["user-service"]


def test_a_capture_without_provenance_is_an_error(tmp_path: Path) -> None:
    """Every capture says where it came from, or nothing in it can be trusted."""
    capture(tmp_path, "user-service", "20261109")
    capture(tmp_path, "user-service", "20261110", provenance=False)
    with pytest.raises(ContractsError, match=r"20261110.*PROVENANCE\.md"):
        capture_dirs(tmp_path, "user-service")


def test_the_latest_capture_is_the_newest(tmp_path: Path) -> None:
    """Checks read the newest capture."""
    capture(tmp_path, "user-service", "20261109")
    newest = capture(tmp_path, "user-service", "20261110")
    assert latest_capture(tmp_path, "user-service") == newest


def test_no_capture_yet_says_how_to_get_one(tmp_path: Path) -> None:
    """Before the laptop capture arrives, the error points at CAPTURE.md."""
    (tmp_path / "user-service").mkdir()
    with pytest.raises(ContractsError, match=r"no capture .*CAPTURE\.md"):
        latest_capture(tmp_path, "user-service")
    with pytest.raises(ContractsError, match="no capture"):
        latest_capture(tmp_path, "order-service")


def test_every_capture_in_this_repo_has_its_provenance() -> None:
    """The rule holds for what is committed here."""
    assert CONTRACTS_ROOT.is_dir()
    for service in services(CONTRACTS_ROOT):
        capture_dirs(CONTRACTS_ROOT, service)


HOME_PATH = re.compile(r"/(?:Users|home)/[\w.-]+")
"""A home directory, as gluon bin/sandbox-export's private-data scan finds one."""

ALLOWED_HOMES = re.compile(r"^/home/(?:runner|model|claude|x)$")
"""Homes that aren't the laptop's: GitHub's runner, the sandbox's, test dummies. (The
placeholder, `/Users/<user>`, isn't a match.)"""


def test_no_capture_names_the_laptops_home() -> None:
    """Every capture's laptop paths replaced (`/Users/<user>/<path-to>/gluon`), as the
    capture scripts do: gluon's sandbox export refuses them otherwise (all-Rust B6)."""
    found = [
        f"{path.relative_to(CONTRACTS_ROOT)}: {match}"
        for path in sorted(CONTRACTS_ROOT.rglob("*"))
        if path.is_file()
        for match in HOME_PATH.findall(path.read_text(encoding="utf-8", errors="replace"))
        if not ALLOWED_HOMES.match(match)
    ]
    assert found == []

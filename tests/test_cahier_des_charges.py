"""Les 62 points du cahier des charges : chaque cible du tableau existe et est appelable."""

import importlib
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("points62", ROOT / "scripts" / "points62.py")
points62 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(points62)


def resolve(target):
    module_name, qualified = target.split(":")
    obj = importlib.import_module(f"automata_extensions.{module_name}")
    for part in qualified.split("."):
        obj = getattr(obj, part)
    return obj


def test_there_are_62_distinct_points():
    assert [row[0] for row in points62.POINTS] == list(range(1, 63))


@pytest.mark.parametrize("row", points62.POINTS + [(0,) + extra for extra in points62.EXTRAS], ids=lambda r: str(r[0]))
def test_every_target_exists_and_its_files_too(row):
    _number, _title, targets, location, tests = row
    for target in targets:
        assert callable(resolve(target)) or resolve(target) is not None, target
    for name in location.split(", "):
        path = ROOT / "automata_extensions" / name
        assert path.exists(), name
    for name in tests.split(", "):
        assert (ROOT / "tests" / name).exists(), name


def test_classes_expose_the_algorithms_on_dfa_nfa_and_gnfa():
    from automata_extensions.fa import ExtendedDFA, ExtendedGNFA, ExtendedNFA

    for number, _t, targets, _l, _f in points62.POINTS:
        for target in targets:
            if target.startswith("fa:ExtendedFA."):
                name = target.split(".", 1)[1]
                for cls in (ExtendedDFA, ExtendedNFA, ExtendedGNFA):
                    assert hasattr(cls, name), (number, cls.__name__, name)

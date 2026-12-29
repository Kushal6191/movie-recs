import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "check_outputs", Path(__file__).resolve().parents[1] / "tools" / "check_outputs.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
same = _mod.same_up_to_rounding


def test_last_digit_rounding_is_accepted():
    assert same('"x": 0.18844467262272477', '"x": 0.1884446726227248')
    assert same("als,0.2764\n", "als,0.2763\n")


def test_real_changes_are_rejected():
    assert not same("als,0.2764\n", "als,0.2752\n")
    assert not same("als,390\n", "als,391\n")
    assert not same("als,0.2764\n", "knn,0.2764\n")
    assert not same("a,1.0\n", "a,1.0\na,1.0\n")

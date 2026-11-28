# tests/documenter/test_logic.py
import pytest

from agents.documenter.logic import logic_unchanged

BASE = "def f(x):\n    return x + 1\n"


def test_added_docstring_is_allowed():
    assert logic_unchanged(BASE, 'def f(x):\n    """Add one."""\n    return x + 1\n')


def test_module_class_and_method_docstrings_allowed():
    before = "class A:\n    def m(self):\n        return 1\n"
    after = '"""Mod."""\nclass A:\n    """Cls."""\n    def m(self):\n        """Meth."""\n        return 1\n'
    assert logic_unchanged(before, after)


def test_comment_changes_allowed():
    assert logic_unchanged(BASE, "def f(x):\n    # add one\n    return x + 1\n")


def test_changed_expression_rejected():
    assert not logic_unchanged(BASE, "def f(x):\n    return x + 2\n")


def test_renamed_function_rejected():
    assert not logic_unchanged(BASE, "def g(x):\n    return x + 1\n")


def test_docstring_only_body_equals_pass_body():
    assert logic_unchanged("def f():\n    pass\n", 'def f():\n    """Doc."""\n')


@pytest.mark.parametrize("bad", ["def f(:\n", "x = 1\x00"])
def test_unparseable_after_is_rejected(bad):
    assert not logic_unchanged(BASE, bad)


def test_unparseable_before_is_rejected():
    assert not logic_unchanged("def f(:\n", BASE)
# tests/fixer/test_postprocess.py
import logging

import pytest

from agents.fixer.postprocess import apply_fixer_output, extract_code

FENCE = "`" * 3


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("x = 1", "x = 1"),
        (f"{FENCE}python\nx = 1\n{FENCE}", "x = 1"),
        (f"{FENCE}\nx = 1\n{FENCE}", "x = 1"),
        (f"Here you go:\n{FENCE}python\nx = 1\n{FENCE}\nDone.", "x = 1"),
        (f"{FENCE}python\nx = 1", "x = 1"),
        ("", ""),
        (
            f"{FENCE}python\na = 1\n{FENCE}\n{FENCE}python\nb = 22222\nc = 3\n{FENCE}",
            "b = 22222\nc = 3",
        ),
    ],
)
def test_extract_code(raw, expected):
    assert extract_code(raw) == expected


def test_apply_cleans_candidate_and_starts_counter():
    state = {"candidate_code": f"{FENCE}python\nx = 1\n{FENCE}"}
    apply_fixer_output(state)
    assert state["candidate_code"] == "x = 1"
    assert state["iteration"] == 1


def test_apply_increments_existing_counter():
    state = {"candidate_code": "x = 1", "iteration": 1}
    apply_fixer_output(state)
    assert state["iteration"] == 2


def test_apply_does_not_touch_current_code():
    state = {"candidate_code": "x = 1", "current_code": "orig"}
    apply_fixer_output(state)
    assert state["current_code"] == "orig"


def test_apply_non_string_candidate_becomes_empty(caplog):
    state = {"candidate_code": None}
    with caplog.at_level(logging.WARNING):
        apply_fixer_output(state)
    assert state["candidate_code"] == ""
    assert state["iteration"] == 1
    assert "no usable code" in caplog.text
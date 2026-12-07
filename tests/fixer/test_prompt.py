# tests/fixer/test_prompt.py
import pytest

from agents.fixer.config import MAX_REPAIR_ATTEMPTS
from agents.fixer.prompt import (
    NO_FEEDBACK_TEXT,
    NO_ISSUES_TEXT,
    build_fixer_instruction,
    format_feedback,
    format_issues,
)

ORIGINAL = "def f(x):\n    return original_marker\n"
CRITICAL = {
    "id": "ISS-001", "line": 2, "symbol": "totl", "severity": "CRITICAL",
    "category": "name", "source": "ruff", "rule": "F821",
    "message": "Undefined name totl",
}
MAJOR = {
    "id": "ISS-002", "line": 5, "symbol": None, "severity": "MAJOR",
    "category": "edge_case", "source": "llm", "rule": None,
    "message": "Empty list divides by zero",
}
NO_LINE = {
    "id": "ISS-009", "line": None, "symbol": None, "severity": "MINOR",
    "category": "smell", "source": "llm", "rule": None, "message": "Long function",
}


def make_state(**overrides):
    state = {"original_code": ORIGINAL, "analysis_issues": [MAJOR, CRITICAL]}
    state.update(overrides)
    return state


def test_issues_sorted_most_severe_first():
    text = format_issues([MAJOR, CRITICAL])
    assert text.index("ISS-001") < text.index("ISS-002")


def test_issue_fields_rendered():
    text = format_issues([CRITICAL])
    assert "line 2" in text and "ruff F821" in text and "[symbol: totl]" in text


def test_issue_without_line_or_rule():
    text = format_issues([NO_LINE])
    assert "no line" in text and "(llm)" in text


@pytest.mark.parametrize("empty", [None, []])
def test_no_issues_placeholder(empty):
    assert format_issues(empty) == NO_ISSUES_TEXT


@pytest.mark.parametrize("empty", [None, "", "   ", [], {}])
def test_empty_feedback_placeholder(empty):
    assert format_feedback(empty) == NO_FEEDBACK_TEXT


def test_dict_feedback_rendered_as_json():
    assert '"failed_tests"' in format_feedback({"failed_tests": ["test_a"]})


def test_first_attempt_falls_back_to_original_code():
    text = build_fixer_instruction(make_state())
    assert "original_marker" in text
    assert f"Attempt 1 of {MAX_REPAIR_ATTEMPTS}." in text


def test_current_code_preferred_over_original():
    text = build_fixer_instruction(make_state(current_code="current_marker = 1"))
    assert "current_marker" in text and "original_marker" not in text


def test_attempt_number_and_max_come_from_state():
    text = build_fixer_instruction(make_state(iteration=2, max_iterations=5))
    assert "Attempt 3 of 5." in text


def test_braces_in_code_and_feedback_survive():
    code = 'data = {"a": 1}\nprint(f"{data}")'
    text = build_fixer_instruction(
        make_state(original_code=code, validation_feedback="KeyError: '{x}'")
    )
    assert code in text and "KeyError: '{x}'" in text


def test_missing_code_raises():
    with pytest.raises(ValueError, match="current_code"):
        build_fixer_instruction({"analysis_issues": []})
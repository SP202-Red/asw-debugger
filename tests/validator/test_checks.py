# tests/validator/test_checks.py
import pytest

from agents.validator.checks import check_syntax, validate_candidate


def test_clean_code_passes():
    assert validate_candidate("x = 1\n").passed


def test_syntax_error_reports_line():
    result = validate_candidate("x = 1\ndef f(:\n    pass\n")
    assert not result.passed
    assert result.findings[0].source == "syntax_check"
    assert result.findings[0].line == 2


def test_undefined_name_is_blocking():
    result = validate_candidate("def f():\n    return totl\n")
    assert [f.rule for f in result.findings] == ["F821"]
    assert result.findings[0].line == 2


def test_style_issue_is_not_blocking():
    assert validate_candidate("import os\n").passed  # F401, not in the blocking set


@pytest.mark.parametrize("empty", ["", "   \n"])
def test_empty_candidate_fails(empty):
    result = validate_candidate(empty)
    assert not result.passed and "empty" in result.findings[0].message


def test_null_bytes_do_not_crash():
    assert check_syntax("x = 1\x00")


def test_feedback_lists_findings():
    text = validate_candidate("def f():\n    return totl\n").to_feedback(2)
    assert "Attempt 2" in text and "line 2" in text and "F821" in text
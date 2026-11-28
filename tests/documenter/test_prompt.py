# tests/documenter/test_prompt.py
import pytest

from agents.documenter.prompt import (
    MAX_DIFF_LINES, NO_CHANGES_TEXT, build_diff, build_documenter_instruction,
)

FINDING = {"source": "ruff", "rule": "F821", "line": 2, "message": "Undefined name"}


def state(**kw):
    base = {"original_code": "a = 1\n", "final_code": "a = 2\n", "status": "FIXED"}
    base.update(kw)
    return base


def test_prompt_contains_status_and_diff():
    text = build_documenter_instruction(state())
    assert "Repair status: FIXED" in text and "-a = 1" in text and "+a = 2" in text


def test_identical_code_reports_no_changes():
    assert build_diff("a\n", "a\n") == NO_CHANGES_TEXT


def test_long_diff_is_truncated():
    text = build_diff("", "\n".join(f"x{i} = {i}" for i in range(500)))
    assert "more diff lines omitted" in text
    assert len(text.splitlines()) == MAX_DIFF_LINES + 1


def test_outstanding_findings_only_when_not_fixed():
    unresolved = build_documenter_instruction(state(status="UNRESOLVED", lint_results=[FINDING]))
    fixed = build_documenter_instruction(state(lint_results=[FINDING]))
    assert "F821" in unresolved and "F821" not in fixed


def test_falls_back_to_current_then_original_code():
    text = build_documenter_instruction({"original_code": "o = 1\n", "current_code": "c = 1\n"})
    assert "c = 1" in text


def test_braces_in_code_survive():
    code = 'd = {"a": 1}\nprint(f"{d}")\n'
    assert code in build_documenter_instruction(state(final_code=code))


def test_missing_code_raises():
    with pytest.raises(ValueError):
        build_documenter_instruction({})
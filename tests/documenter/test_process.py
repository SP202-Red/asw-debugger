# tests/documenter/test_postprocess.py
import json

from agents.documenter.postprocess import (
    WARN_BAD_OUTPUT,
    WARN_CODE_REJECTED,
    apply_documenter_output,
    parse_report,
)

FINAL = "def f(x):\n    return x + 1\n"
GOOD_DOC = 'def f(x):\n    """Add one."""\n    return x + 1\n'


def report(code=GOOD_DOC, **kw):
    data = {
        "documented_code": code,
        "readme_md": "# README",
        "change_summary": "Fixed it.",
        "remaining_issues": [],
    }
    data.update(kw)
    return data


def state(**kw):
    base = {
        "final_code": FINAL,
        "status": "FIXED",
        "iteration": 1,
        "documentation_report": report(),
    }
    base.update(kw)
    return base


def test_valid_output_is_accepted():
    s = state()
    apply_documenter_output(s)
    assert s["documented_code"] == GOOD_DOC
    assert s["documentation"] == "# README" and s["documentation_warnings"] == []


def test_logic_change_is_rejected_and_final_code_kept():
    s = state(documentation_report=report(code="def f(x):\n    return x - 1\n"))
    apply_documenter_output(s)
    assert s["documented_code"] == FINAL
    assert s["documentation_warnings"] == [WARN_CODE_REJECTED]


def test_fenced_documented_code_is_cleaned():
    s = state(documentation_report=report(code=f"```python\n{GOOD_DOC}```"))
    apply_documenter_output(s)
    assert s["documented_code"].startswith("def f")


def test_json_string_output_is_parsed():
    s = state(documentation_report=json.dumps(report()))
    apply_documenter_output(s)
    assert s["documented_code"] == GOOD_DOC


def test_invalid_output_falls_back_without_crashing():
    s = state(documentation_report="not json")
    apply_documenter_output(s)
    assert s["documented_code"] == FINAL and s["documentation"] == ""
    assert s["documentation_warnings"] == [WARN_BAD_OUTPUT]
    assert "Status: FIXED" in s["change_summary"]


def test_missing_output_falls_back():
    s = state()
    del s["documentation_report"]
    apply_documenter_output(s)
    assert s["documentation_warnings"] == [WARN_BAD_OUTPUT]


def test_fixed_summary_notes_no_tests():
    s = state()
    apply_documenter_output(s)
    assert s["change_summary"].startswith("Status: FIXED after 1 attempt(s)")
    assert "No tests were run" in s["change_summary"]


def test_fixed_with_test_results_omits_no_tests_note():
    s = state(test_results={"passed": 3})
    apply_documenter_output(s)
    assert "No tests were run" not in s["change_summary"]


def test_unresolved_summary_cannot_be_overridden_by_llm():
    finding = {"source": "ruff", "rule": "F821", "line": 2, "message": "Undefined name"}
    s = state(
        status="UNRESOLVED",
        iteration=3,
        lint_results=[finding],
        documentation_report=report(change_summary="Everything is fixed!"),
    )
    apply_documenter_output(s)
    assert s["change_summary"].startswith("Status: UNRESOLVED after 3 attempt(s)")
    assert "F821" in s["change_summary"]


def test_remaining_issues_appended():
    s = state(documentation_report=report(remaining_issues=["No input validation"]))
    apply_documenter_output(s)
    assert "- No input validation" in s["change_summary"]


def test_unparseable_final_code_is_never_replaced():
    s = state(final_code="def f(:\n", status="UNRESOLVED", iteration=3)
    apply_documenter_output(s)
    assert s["documented_code"] == "def f(:\n"
    assert s["documentation_warnings"] == [WARN_CODE_REJECTED]


def test_parse_report_rejects_wrong_types():
    assert parse_report(None) is None and parse_report(["x"]) is None
    assert parse_report({"documented_code": "x"}) is None  # missing fields


def test_no_issues_found_accepts_documentation():
    s = state(
        status="NO_ISSUES_FOUND",
        iteration=0,
        documentation_report=report(change_summary="Added documentation."),
    )

    apply_documenter_output(s)

    assert s["documented_code"] == GOOD_DOC
    assert s["documentation"] == "# README"
    assert s["documentation_warnings"] == []


def test_no_issues_found_has_correct_status():
    s = state(
        status="NO_ISSUES_FOUND",
        iteration=0,
    )

    apply_documenter_output(s)

    assert s["change_summary"].startswith("Status: NO_ISSUES_FOUND")

    assert "repair process was skipped" in s["change_summary"]


def test_unresolved_code_is_preserved():
    s = state(
        status="UNRESOLVED",
        iteration=3,
        documentation_report=report(change_summary="Everything is fixed!"),
    )

    apply_documenter_output(s)

    assert s["documented_code"] == FINAL
    assert s["documentation"] == ""
    assert "Everything is fixed!" not in s["change_summary"]
    assert s["change_summary"].startswith("Status: UNRESOLVED")

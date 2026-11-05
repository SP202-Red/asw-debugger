# tests/validator/test_decision.py
from agents.validator.checks import Finding, ValidationResult
from agents.validator.decision import build_update

OK = ValidationResult(())
BAD = ValidationResult((Finding("ruff", "F821", 2, "Undefined name"),))


def state(**kw):
    base = {"original_code": "orig", "candidate_code": "cand",
            "iteration": 1, "max_iterations": 3}
    base.update(kw)
    return base


def test_pass_marks_fixed_and_stops():
    update, stop = build_update(state(), OK)
    assert stop and update["status"] == "FIXED"
    assert update["final_code"] == "cand" and update["validation_feedback"] == ""


def test_fail_before_limit_continues():
    update, stop = build_update(state(iteration=2), BAD)
    assert not stop and update["status"] == "IN_PROGRESS"
    assert "Attempt 2" in update["validation_feedback"]
    assert update["current_code"] == "cand"  # failed candidate is promoted


def test_fail_at_limit_is_unresolved_and_stops():
    update, stop = build_update(state(iteration=3), BAD)
    assert stop and update["status"] == "UNRESOLVED"
    assert update["final_code"] == "cand"


def test_empty_candidate_not_promoted():
    update, _ = build_update(state(candidate_code="", current_code="prev"), BAD)
    assert "current_code" not in update


def test_unresolved_with_empty_candidate_keeps_previous_code():
    update, _ = build_update(state(candidate_code="", current_code="prev", iteration=3), BAD)
    assert update["final_code"] == "prev"


def test_history_appends_and_preserves_earlier_entries():
    prior = [{"attempt": 1, "passed": False}]
    update, _ = build_update(state(iteration=2, attempt_history=prior), OK)
    assert len(update["attempt_history"]) == 2 and update["attempt_history"][0] == prior[0]


def test_max_defaults_to_three():
    s = state(iteration=3)
    del s["max_iterations"]
    assert build_update(s, BAD)[0]["status"] == "UNRESOLVED"
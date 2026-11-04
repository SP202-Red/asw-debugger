# agents/validator/decision.py
"""Pure decision logic: turns a validation result into a state update."""

from collections.abc import Mapping
from typing import Any

from agents.fixer.config import MAX_REPAIR_ATTEMPTS
from agents.fixer.state_keys import (
    STATE_ATTEMPT_HISTORY, STATE_CANDIDATE, STATE_CURRENT_CODE, STATE_FEEDBACK,
    STATE_FINAL_CODE, STATE_ITERATION, STATE_LINT_RESULTS, STATE_MAX_ITERATIONS,
    STATE_ORIGINAL_CODE, STATE_STATUS, STATUS_FIXED, STATUS_IN_PROGRESS,
    STATUS_UNRESOLVED,
)
from .checks import ValidationResult


def build_update(
    state: Mapping[str, Any], result: ValidationResult
) -> tuple[dict[str, Any], bool]:
    """Compute the state delta and whether the loop should stop.

    Returns:
        (state_delta, should_stop). Stops on a pass or when the last
        allowed attempt has failed.
    """
    attempt = int(state.get(STATE_ITERATION, 0))
    max_attempts = int(state.get(STATE_MAX_ITERATIONS, MAX_REPAIR_ATTEMPTS))
    candidate = state.get(STATE_CANDIDATE) or ""
    findings = result.to_dicts()

    history = list(state.get(STATE_ATTEMPT_HISTORY, []))
    history.append(
        {"attempt": attempt, "passed": result.passed, "findings": findings,
         "candidate_code": candidate}
    )
    update: dict[str, Any] = {
        STATE_ATTEMPT_HISTORY: history,
        STATE_LINT_RESULTS: findings,
    }
    if candidate:  # never promote an empty candidate
        update[STATE_CURRENT_CODE] = candidate
    current = update.get(STATE_CURRENT_CODE) or state.get(STATE_CURRENT_CODE) \
        or state.get(STATE_ORIGINAL_CODE, "")

    if result.passed:
        update.update({STATE_STATUS: STATUS_FIXED, STATE_FINAL_CODE: candidate,
                       STATE_FEEDBACK: ""})
        return update, True

    update[STATE_FEEDBACK] = result.to_feedback(attempt)
    if attempt >= max_attempts:
        update.update({STATE_STATUS: STATUS_UNRESOLVED, STATE_FINAL_CODE: current})
        return update, True
    update[STATE_STATUS] = STATUS_IN_PROGRESS
    return update, False
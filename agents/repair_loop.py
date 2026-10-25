# agents/repair_loop.py
"""Fixer/Validator loop: repeats until the code validates or attempts run out."""

from google.adk.agents import LoopAgent

from agents.fixer.agent import fixer
from agents.fixer.config import MAX_REPAIR_ATTEMPTS
from agents.fixer.state_keys import (
    STATE_ATTEMPT_HISTORY, STATE_ITERATION, STATE_MAX_ITERATIONS,
    STATE_ORIGINAL_CODE, STATE_STATUS, STATUS_IN_PROGRESS,
)
from agents.validator.agent import validator

repair_loop = LoopAgent(
    name="repair_loop",
    description="Fixer proposes, Validator checks; max 3 attempts.",
    sub_agents=[fixer, validator],
    max_iterations=MAX_REPAIR_ATTEMPTS,
)


def initial_state(original_code: str, analysis_issues: list[dict]) -> dict:
    """Session state to seed before the loop (normally after the Analyst runs)."""
    return {
        STATE_ORIGINAL_CODE: original_code,
        "analysis_issues": analysis_issues,
        STATE_ITERATION: 0,
        STATE_MAX_ITERATIONS: MAX_REPAIR_ATTEMPTS,
        STATE_ATTEMPT_HISTORY: [],
        STATE_STATUS: STATUS_IN_PROGRESS,
    }
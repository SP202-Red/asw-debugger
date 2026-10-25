"""Builds the Fixer's instruction from session state."""

import json
from collections.abc import Mapping, Sequence
from typing import Any

from .config import MAX_REPAIR_ATTEMPTS
from .state_keys import (
    STATE_CURRENT_CODE,
    STATE_FEEDBACK,
    STATE_ISSUES,
    STATE_ITERATION,
    STATE_MAX_ITERATIONS,
    STATE_ORIGINAL_CODE,
)

NO_ISSUES_TEXT = "(none reported)"
NO_FEEDBACK_TEXT = "(none yet: this is the first attempt)"
_SEVERITY_RANK = {"CRITICAL": 0, "MAJOR": 1, "MINOR": 2, "STYLE": 3}

FIXER_TEMPLATE = """\
You are a senior software engineer repairing Python code.

Attempt {attempt} of {max_attempts}.

<current_code>
{code}
</current_code>

Issues found by analysis of the ORIGINAL submission, most severe first.
Line numbers refer to the original code and may have shifted if earlier
attempts edited it:
<issues>
{issues}
</issues>

Latest validation feedback (explains why the previous attempt failed):
<validation_feedback>
{feedback}
</validation_feedback>

Rules:
- Resolve every CRITICAL issue. Resolve MAJOR issues unless doing so would
  change the code's intended behavior.
- Leave MINOR and STYLE issues alone unless the fix is trivial and cannot
  change behavior.
- Make the smallest change that works. Do not refactor or rename unrelated code.
- If validation feedback is present, address it.
- Output ONLY the complete corrected Python source. No explanations and no
  markdown fences.
"""


def _sort_key(issue: Mapping[str, Any]) -> tuple[int, bool, int]:
    line = issue.get("line")
    rank = _SEVERITY_RANK.get(str(issue.get("severity")), len(_SEVERITY_RANK))
    return (rank, line is None, line or 0)


def format_issues(issues: Sequence[Mapping[str, Any]] | None) -> str:
    """Render Analyst issues as one line each, most severe first."""
    if not issues:
        return NO_ISSUES_TEXT
    rendered = []
    for issue in sorted(issues, key=_sort_key):
        line = issue.get("line")
        location = f"line {line}" if line is not None else "no line"
        origin = " ".join(
            str(part) for part in (issue.get("source"), issue.get("rule")) if part
        )
        symbol = f" [symbol: {issue['symbol']}]" if issue.get("symbol") else ""
        rendered.append(
            f"- {issue.get('id', '?')} [{issue.get('severity', '?')}] "
            f"{location} ({origin or 'unknown'}): {issue.get('message', '')}{symbol}"
        )
    return "\n".join(rendered)


def format_feedback(feedback: Any) -> str:
    """Render validation feedback (str or JSON-able) for the prompt."""
    if not feedback:
        return NO_FEEDBACK_TEXT
    if isinstance(feedback, str):
        return feedback.strip() or NO_FEEDBACK_TEXT
    return json.dumps(feedback, indent=2, default=str)


def build_fixer_instruction(state: Mapping[str, Any]) -> str:
    """Build the Fixer prompt from session state.

    Raises:
        ValueError: if neither current_code nor original_code is in state.
    """
    code = state.get(STATE_CURRENT_CODE) or state.get(STATE_ORIGINAL_CODE)
    if not code:
        raise ValueError(
            f"Session state needs '{STATE_CURRENT_CODE}' or '{STATE_ORIGINAL_CODE}'."
        )
    return FIXER_TEMPLATE.format(
        attempt=int(state.get(STATE_ITERATION, 0)) + 1,
        max_attempts=int(state.get(STATE_MAX_ITERATIONS, MAX_REPAIR_ATTEMPTS)),
        code=code,
        issues=format_issues(state.get(STATE_ISSUES)),
        feedback=format_feedback(state.get(STATE_FEEDBACK)),
    )
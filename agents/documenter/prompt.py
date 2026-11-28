# agents/documenter/prompt.py
"""Builds the Documenter's instruction from session state."""

import difflib
from collections.abc import Mapping, Sequence
from typing import Any

from agents.fixer.prompt import format_issues
from agents.fixer.state_keys import (
    STATE_CURRENT_CODE, STATE_FINAL_CODE, STATE_ISSUES, STATE_LINT_RESULTS,
    STATE_ORIGINAL_CODE, STATE_STATUS, STATUS_FIXED,
)

MAX_DIFF_LINES = 200
NO_CHANGES_TEXT = "(no changes were made to the code)"
NO_FINDINGS_TEXT = "(none)"

DOCUMENTER_TEMPLATE = """\
You are a technical writer documenting Python code that went through an
automated repair pipeline.

Repair status: {status}

<original_code>
{original}
</original_code>

<final_code>
{final}
</final_code>

Changes made (unified diff, original to final):
<diff>
{diff}
</diff>

Issues the analysis found in the original code:
<issues>
{issues}
</issues>

Findings that still failed validation on the last attempt:
<outstanding_findings>
{outstanding}
</outstanding_findings>

Produce these fields:
1. documented_code: the final code with docstrings added or improved (PEP 257).
   Change ONLY docstrings and comments. Do not alter, reorder, rename, add or
   remove any executable statement. If unsure, leave the code as it is.
2. readme_md: README.md content for this code: purpose, a short usage example,
   and parameters/returns of the public functions. Describe only behavior
   visible in the code.
3. change_summary: a concise explanation of what changed and why, based only on
   the diff and the issues. If the status is not FIXED, say the repair could not
   be validated. Never claim the code was fixed unless the status is FIXED.
4. remaining_issues: problems still present, or concerns you noticed but did
   not change.
"""


def build_diff(original: str, final: str) -> str:
    """Unified diff of original vs final, truncated to MAX_DIFF_LINES."""
    lines = list(
        difflib.unified_diff(
            original.splitlines(), final.splitlines(),
            fromfile="original", tofile="final", lineterm="",
        )
    )
    if not lines:
        return NO_CHANGES_TEXT
    if len(lines) > MAX_DIFF_LINES:
        omitted = len(lines) - MAX_DIFF_LINES
        lines = lines[:MAX_DIFF_LINES] + [f"... ({omitted} more diff lines omitted)"]
    return "\n".join(lines)


def format_findings(findings: Sequence[Mapping[str, Any]] | None) -> str:
    """Render validator findings one per line; empty string if none."""
    rendered = []
    for f in findings or []:
        line = f.get("line")
        where = f"line {line}" if line is not None else "no line"
        origin = " ".join(str(p) for p in (f.get("source"), f.get("rule")) if p)
        rendered.append(f"- {where} ({origin or 'unknown'}): {f.get('message', '')}")
    return "\n".join(rendered)


def build_documenter_instruction(state: Mapping[str, Any]) -> str:
    """Build the Documenter prompt from session state.

    Raises:
        ValueError: if no code is available in state.
    """
    original = state.get(STATE_ORIGINAL_CODE) or ""
    final = (
        state.get(STATE_FINAL_CODE) or state.get(STATE_CURRENT_CODE) or original
    )
    if not final:
        raise ValueError("Session state has no code to document.")
    status = state.get(STATE_STATUS, "UNKNOWN")
    outstanding = (
        "" if status == STATUS_FIXED else format_findings(state.get(STATE_LINT_RESULTS))
    )
    return DOCUMENTER_TEMPLATE.format(
        status=status,
        original=original or final,
        final=final,
        diff=build_diff(original or final, final),
        issues=format_issues(state.get(STATE_ISSUES)),
        outstanding=outstanding or NO_FINDINGS_TEXT,
    )
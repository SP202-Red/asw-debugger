# agents/documenter/postprocess.py
"""Validates Documenter output and writes final documentation state."""

import json
import logging
from collections.abc import MutableMapping
from typing import Any

from google.adk.agents.callback_context import CallbackContext
from pydantic import ValidationError

from agents.fixer.postprocess import extract_code
from agents.fixer.state_keys import (
    STATE_CHANGE_SUMMARY,
    STATE_CURRENT_CODE,
    STATE_DOC_WARNINGS,
    STATE_DOCUMENTATION,
    STATE_DOCUMENTATION_REPORT,
    STATE_DOCUMENTED_CODE,
    STATE_FINAL_CODE,
    STATE_ITERATION,
    STATE_LINT_RESULTS,
    STATE_ORIGINAL_CODE,
    STATE_STATUS,
    STATE_TEST_RESULTS,
    STATUS_FIXED,
    STATUS_NO_ISSUES_FOUND,
    STATUS_UNRESOLVED,
)
from .logic import logic_unchanged
from .prompt import format_findings
from .schemas import DocumentationResult

logger = logging.getLogger(__name__)

WARN_BAD_OUTPUT = (
    "Documenter output was missing or invalid; no documentation was generated."
)
WARN_CODE_REJECTED = (
    "Documented code was discarded: it did not parse or differed from the final "
    "code by more than docstrings and comments. The final code is shown unchanged."
)


def parse_report(raw: Any) -> DocumentationResult | None:
    """Parse the stored Documenter output (dict or JSON string); None if invalid."""
    try:
        if isinstance(raw, str):
            return DocumentationResult.model_validate_json(raw)
        if isinstance(raw, dict):
            return DocumentationResult.model_validate(raw)
    except ValidationError:
        return None
    return None


def build_status_note(state: MutableMapping[str, Any]) -> str:
    """Generate a deterministic summary of the repair status."""

    status = state.get(STATE_STATUS)
    attempts = int(state.get(STATE_ITERATION, 0))

    if status == STATUS_FIXED:
        lines = [
            f"Status: FIXED after {attempts} attempt(s). "
            "The final code passed the validator's checks."
        ]

        if not state.get(STATE_TEST_RESULTS):
            lines.append(
                "No tests were run, so behavioral correctness is not guaranteed."
            )

        return "\n".join(lines)

    if status == STATUS_NO_ISSUES_FOUND:
        return (
            "Status: NO_ISSUES_FOUND. "
            "No CRITICAL or MAJOR issues were detected. "
            "The repair process was skipped. "
            "The original code was preserved before documentation."
        )

    if status == STATUS_UNRESOLVED:
        lines = [
            f"Status: UNRESOLVED after {attempts} attempt(s). "
            "The final code could not be validated and "
            "must not be treated as fixed."
        ]

        findings = format_findings(state.get(STATE_LINT_RESULTS))

        if findings:
            lines += [
                "Outstanding validation findings:",
                findings,
            ]

        return "\n".join(lines)

    return "Status: UNKNOWN. The repair outcome could not be determined."


def apply_documenter_output(state: MutableMapping[str, Any]) -> None:
    """Write documentation, documented_code, change_summary and warnings to state."""
    final_code = (
        state.get(STATE_FINAL_CODE)
        or state.get(STATE_CURRENT_CODE)
        or state.get(STATE_ORIGINAL_CODE)
        or ""
    )
    warnings: list[str] = []
    report = parse_report(state.get(STATE_DOCUMENTATION_REPORT))

    if report is None:
        warnings.append(WARN_BAD_OUTPUT)
        documented, readme, body = final_code, "", ""
    else:
        candidate = extract_code(report.documented_code)
        if candidate and logic_unchanged(final_code, candidate):
            documented = candidate.rstrip("\n") + "\n"
        else:
            documented = final_code
            warnings.append(WARN_CODE_REJECTED)
        readme = report.readme_md.strip()
        body = report.change_summary.strip()
        if report.remaining_issues:
            items = "\n".join(f"- {issue}" for issue in report.remaining_issues)
            body = f"{body}\n\nRemaining issues:\n{items}".strip()

    # Unresolved code must not be presented as repaired or documented.
    if state.get(STATE_STATUS) == STATUS_UNRESOLVED:
        documented = final_code
        readme = ""
        body = ""

    note = build_status_note(state)
    state[STATE_DOCUMENTED_CODE] = documented
    state[STATE_DOCUMENTATION] = readme
    state[STATE_CHANGE_SUMMARY] = f"{note}\n\n{body}" if body else note
    state[STATE_DOC_WARNINGS] = warnings
    for warning in warnings:
        logger.warning(warning)


def postprocess_documenter_output(callback_context: CallbackContext) -> None:
    """after_agent_callback: delegate to apply_documenter_output."""
    apply_documenter_output(callback_context.state)

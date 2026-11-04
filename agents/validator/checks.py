# agents/validator/checks.py
"""Deterministic validation of a candidate repair. No LLM involved."""

import json
import subprocess
import sys
from dataclasses import asdict, dataclass

# Ruff rules for runtime errors: syntax (E9), invalid comparisons/asserts (F63),
# syntax-like errors (F7), undefined names (F82). Style rules are deliberately excluded.
BLOCKING_RUFF_SELECT = "E9,F63,F7,F82"
RUFF_TIMEOUT_SECONDS = 30


class CheckerError(RuntimeError):
    """A checking tool failed to run (infrastructure problem, not a code problem)."""


@dataclass(frozen=True)
class Finding:
    """One blocking problem found in the candidate."""

    source: str
    rule: str | None
    line: int | None
    message: str


@dataclass(frozen=True)
class ValidationResult:
    """Outcome of validating one candidate."""

    findings: tuple[Finding, ...]

    @property
    def passed(self) -> bool:
        """True when no blocking finding exists."""
        return not self.findings

    def to_dicts(self) -> list[dict]:
        """Serialise findings for session state."""
        return [asdict(f) for f in self.findings]

    def to_feedback(self, attempt: int) -> str:
        """Render raw checker output as baseline feedback for the Fixer."""
        lines = [f"Attempt {attempt} failed validation with {len(self.findings)} blocking finding(s):"]
        for f in self.findings:
            where = f"line {f.line}" if f.line is not None else "no line"
            origin = f"{f.source} {f.rule}" if f.rule else f.source
            lines.append(f"- {where} ({origin}): {f.message}")
        return "\n".join(lines)


def check_syntax(code: str) -> list[Finding]:
    """Compile the code (never executes it) and report a syntax error."""
    try:
        compile(code, "<candidate>", "exec")
    except SyntaxError as exc:
        return [Finding("syntax_check", None, exc.lineno, exc.msg)]
    except ValueError as exc:  # e.g. null bytes in source
        return [Finding("syntax_check", None, None, str(exc))]
    return []


def check_ruff(code: str) -> list[Finding]:
    """Run Ruff's runtime-error rules on the code via stdin.

    Raises:
        CheckerError: if Ruff cannot run or returns unparseable output.
    """
    command = [
        sys.executable, "-m", "ruff", "check", "--isolated",
        "--output-format=json", "--select", BLOCKING_RUFF_SELECT,
        "--stdin-filename", "candidate.py", "-",
    ]
    try:
        proc = subprocess.run(
            command, input=code, capture_output=True, text=True,
            timeout=RUFF_TIMEOUT_SECONDS, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CheckerError(f"ruff failed to run: {exc}") from exc
    if proc.returncode not in (0, 1):  # 1 means "violations found"
        raise CheckerError(f"ruff exited {proc.returncode}: {proc.stderr.strip()}")
    try:
        raw = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError as exc:
        raise CheckerError(f"ruff produced invalid JSON: {exc}") from exc
    return [
        Finding("ruff", item.get("code"), (item.get("location") or {}).get("row"),
                item.get("message", ""))
        for item in raw
    ]


def validate_candidate(code: str) -> ValidationResult:
    """Validate a candidate: syntax first, then Ruff if it parses."""
    if not code.strip():
        return ValidationResult((Finding("syntax_check", None, None, "Candidate code is empty."),))
    syntax = check_syntax(code)
    if syntax:
        return ValidationResult(tuple(syntax))
    return ValidationResult(tuple(check_ruff(code)))
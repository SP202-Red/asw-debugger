import ast
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.yaml"


def load_config() -> dict:
    with CONFIG_PATH.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


CONFIG = load_config()


def make_finding(
    *,
    line,
    symbol,
    severity,
    category,
    source,
    rule,
    message,
) -> dict:
    return {
        "line": line,
        "symbol": symbol,
        "severity": severity,
        "category": category,
        "source": source,
        "rule": rule,
        "message": message,
    }


def check_syntax(source_code: str) -> tuple[bool, list[dict]]:
    try:
        ast.parse(source_code)
        return True, []

    except SyntaxError as error:
        finding = make_finding(
            line=error.lineno,
            symbol=None,
            severity="CRITICAL",
            category="syntax",
            source="syntax_check",
            rule="SyntaxError",
            message=error.msg,
        )

        return False, [finding]


def ruff_severity(rule: str) -> str:
    config = CONFIG["severity"]["ruff"]

    if rule == "invalid-syntax":
        return "CRITICAL"

    if rule in config["critical"]:
        return "CRITICAL"

    if rule in config["minor"]:
        return "MINOR"

    if rule.startswith(("E", "W")):
        return "STYLE"

    return config["default"]


def ruff_category(rule: str) -> str:
    if rule == "invalid-syntax":
        return "syntax"

    if rule in {"F821", "F822", "F823"}:
        return "name"

    if rule in {"F401", "F841"}:
        return "smell"

    if rule.startswith("SIM"):
        return "smell"

    if rule.startswith(("E", "W")):
        return "style"

    return "other"


def run_ruff(file_path: Path) -> tuple[list[dict], list[str]]:
    limitations = []

    ruff_executable = shutil.which("ruff")

    if ruff_executable is None:
        return [], ["Ruff executable was not found."]

    try:
        result = subprocess.run(
            [
                ruff_executable,
                "check",
                str(file_path),
                "--output-format",
                "json",
                "--no-cache",
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )

    except subprocess.TimeoutExpired:
        return [], ["Ruff timed out."]

    # Ruff:
    # 0 = no violations
    # 1 = violations found
    # 2 = tool/config/internal failure
    if result.returncode == 2:
        return [], [f"Ruff failed: {result.stderr.strip() or 'unknown error'}"]

    try:
        raw_findings = json.loads(result.stdout or "[]")
    except json.JSONDecodeError:
        return [], ["Ruff returned invalid JSON output."]

    findings = []

    tooling_errors = set(CONFIG["severity"]["ruff"]["tooling_errors"])

    for item in raw_findings:
        rule = item.get("code")

        if rule in tooling_errors:
            limitations.append(f"Ruff tooling error {rule}: {item.get('message', '')}")
            continue

        location = item.get("location") or {}

        findings.append(
            make_finding(
                line=location.get("row"),
                symbol=None,
                severity=ruff_severity(rule or ""),
                category=ruff_category(rule or ""),
                source="ruff",
                rule=rule,
                message=item.get("message", ""),
            )
        )

    return findings, limitations


def pylint_severity(message_id: str, message_type: str) -> str | None:
    config = CONFIG["severity"]["pylint"]

    if message_type in {"fatal", "error"}:
        return "CRITICAL"

    if message_type == "info":
        return None

    if message_id in config["major"]:
        return "MAJOR"

    if message_id in config["minor"]:
        return "MINOR"

    if message_type == "refactor":
        return "MINOR"

    if message_type == "convention":
        return "STYLE"

    if message_type == "warning":
        return config["warning_default"]

    return "MINOR"


def pylint_category(message_id: str, message_type: str) -> str:
    if message_id == "E0001":
        return "syntax"

    if message_id in {"W0631"}:
        return "loop"

    if message_id in {"W0102"}:
        return "edge_case"

    if message_id in {"W0611", "W0612"}:
        return "smell"

    if message_id in {"E0601", "E0602"}:
        return "name"

    if message_type == "convention":
        return "style"

    if message_type == "refactor":
        return "smell"

    return "other"


def run_pylint(file_path: Path) -> tuple[list[dict], list[str]]:
    limitations = []

    pylint_executable = shutil.which("pylint")

    if pylint_executable is None:
        return [], ["Pylint executable was not found."]

    try:
        result = subprocess.run(
            [
                pylint_executable,
                str(file_path),
                "--output-format=json2",
                "--reports=n",
                "--score=n",
                "--persistent=n",
            ],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )

    except subprocess.TimeoutExpired:
        return [], ["Pylint timed out."]

    # 32 in Pylint means a usage/tool problem.
    if result.returncode & 32:
        return [], [f"Pylint failed: {result.stderr.strip() or 'usage error'}"]

    try:
        payload = json.loads(result.stdout or '{"messages": []}')
    except json.JSONDecodeError:
        return [], ["Pylint returned invalid JSON output."]

    findings = []

    for item in payload.get("messages", []):
        message_id = item.get("messageId", "")
        message_type = item.get("type", "")

        severity = pylint_severity(
            message_id,
            message_type,
        )

        # Informational messages are ignored.
        if severity is None:
            continue

        findings.append(
            make_finding(
                line=item.get("line"),
                symbol=item.get("obj") or None,
                severity=severity,
                category=pylint_category(
                    message_id,
                    message_type,
                ),
                source="pylint",
                rule=message_id,
                message=item.get("message", ""),
            )
        )

    return findings, limitations


def build_baseline(source_code: str) -> dict:
    syntax_ok, syntax_findings = check_syntax(source_code)

    limitations = []

    with tempfile.TemporaryDirectory() as temp_dir:
        file_path = Path(temp_dir) / "submission.py"

        file_path.write_text(
            source_code,
            encoding="utf-8",
        )

        ruff_findings, ruff_limitations = run_ruff(file_path)
        pylint_findings, pylint_limitations = run_pylint(file_path)

    limitations.extend(ruff_limitations)
    limitations.extend(pylint_limitations)

    findings = syntax_findings + ruff_findings + pylint_findings

    counts = {
        "CRITICAL": 0,
        "MAJOR": 0,
        "MINOR": 0,
        "STYLE": 0,
    }

    for finding in findings:
        counts[finding["severity"]] += 1

    return {
        "attempt": 0,
        "syntax_ok": syntax_ok,
        "counts": counts,
        "findings": findings,
        "limitations": limitations,
    }

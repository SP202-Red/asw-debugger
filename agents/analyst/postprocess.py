from google.adk.agents.callback_context import CallbackContext

from .schemas import AnalysisReport, AnalystIssue, Issue


def has_higher_severity_issue_on_same_line(
    issues: list[AnalystIssue],
    candidate: AnalystIssue,
) -> bool:
    """
    Return True when the candidate is a low-severity finding
    on a line that already has a CRITICAL or MAJOR issue.

    This is used only to reduce redundant LLM MINOR/STYLE noise.
    """
    if candidate.line is None:
        return False

    if candidate.severity not in {"MINOR", "STYLE"}:
        return False

    for existing in issues:
        if existing.line == candidate.line and existing.severity in {
            "CRITICAL",
            "MAJOR",
        }:
            return True

    return False


def build_analysis_issues(
    report_data: dict,
    baseline: dict,
) -> list[Issue]:
    """
    Combine deterministic baseline findings with additional
    semantic LLM findings.

    The baseline is treated as the source of truth for deterministic
    findings. LLM-only findings are normalized and filtered before
    final issue IDs are assigned.
    """

    report = AnalysisReport.model_validate(report_data)

    combined: list[AnalystIssue] = []

    # 1. Preserve deterministic baseline findings
    seen_baseline: set[tuple] = set()

    for finding_data in baseline.get("findings", []):
        finding = AnalystIssue.model_validate(finding_data)

        if finding.rule is not None:
            key = (
                finding.line,
                finding.rule,
            )
        else:
            key = (
                finding.line,
                finding.source,
                finding.category,
                finding.message.strip().lower(),
            )

        if key in seen_baseline:
            continue

        seen_baseline.add(key)
        combined.append(finding)

    # 2. Add additional LLM findings
    seen_llm: set[tuple] = set()

    for issue in report.issues:
        # Deterministic findings returned by Gemini are ignored here
        # because the real baseline above is the authoritative source.
        if issue.source != "llm":
            continue

        data = issue.model_dump()

        # LLM findings cannot claim deterministic rule codes.
        data["rule"] = None

        # LLM-only finding can never be CRITICAL.
        if data["severity"] == "CRITICAL":
            data["severity"] = "MAJOR"

        normalized_issue = AnalystIssue.model_validate(data)

        # Noise reduction
        # If this is merely a MINOR/STYLE observation on a line
        # that already has a serious finding, do not show it.
        if has_higher_severity_issue_on_same_line(
            combined,
            normalized_issue,
        ):
            continue

        # Prevent exact/repeated LLM findings.
        key = (
            normalized_issue.line,
            normalized_issue.category,
            normalized_issue.symbol,
            normalized_issue.message.strip().lower(),
        )

        if key in seen_llm:
            continue

        seen_llm.add(key)
        combined.append(normalized_issue)

    # 3. Assign final stable issue IDs
    final_issues: list[Issue] = []

    for index, issue in enumerate(combined, start=1):
        final_issues.append(
            Issue(
                id=f"ISS-{index:03d}",
                **issue.model_dump(),
            )
        )

    return final_issues


def postprocess_analyst_output(
    callback_context: CallbackContext,
):
    """
    ADK after-agent callback.

    Reads the raw structured Gemini response and the deterministic
    baseline from session state, then writes the final normalized
    analysis_issues list back into session state.
    """

    report_data = callback_context.state.get("analysis_report")

    if report_data is None:
        return None

    baseline = callback_context.state.get(
        "baseline",
        {
            "syntax_ok": True,
            "findings": [],
        },
    )

    issues = build_analysis_issues(
        report_data=report_data,
        baseline=baseline,
    )

    callback_context.state["analysis_issues"] = [issue.model_dump() for issue in issues]

    return None

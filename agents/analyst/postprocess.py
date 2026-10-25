from google.adk.agents.callback_context import CallbackContext

from .schemas import AnalysisReport, AnalystIssue, Issue


def build_analysis_issues(
    report_data: dict,
    baseline: dict,
) -> list[Issue]:
    report = AnalysisReport.model_validate(report_data)

    combined: list[AnalystIssue] = []

    # 1. Baseline is the source of truth for deterministic findings.
    seen_baseline: set[tuple] = set()

    for finding_data in baseline.get("findings", []):
        finding = AnalystIssue.model_validate(finding_data)

        key = (
            finding.source,
            finding.rule,
            finding.line,
        )

        if key not in seen_baseline:
            seen_baseline.add(key)
            combined.append(finding)

    # 2. Add only actual LLM findings from the model response.
    seen_llm: set[tuple] = set()

    for issue in report.issues:
        if issue.source != "llm":
            continue

        data = issue.model_dump()

        # LLM findings never have deterministic rule codes.
        data["rule"] = None

        # LLM-only findings cannot be CRITICAL.
        if data["severity"] == "CRITICAL":
            data["severity"] = "MAJOR"

        normalized_issue = AnalystIssue.model_validate(data)

        key = (
            normalized_issue.line,
            normalized_issue.category,
            normalized_issue.symbol,
            normalized_issue.message.strip().lower(),
        )

        if key not in seen_llm:
            seen_llm.add(key)
            combined.append(normalized_issue)

    # 3. Assign stable issue IDs.
    final_issues = []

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
    report_data = callback_context.state.get("analysis_report")

    if report_data is None:
        return None

    baseline = callback_context.state.get(
        "baseline",
        {"findings": []},
    )

    issues = build_analysis_issues(
        report_data=report_data,
        baseline=baseline,
    )

    callback_context.state["analysis_issues"] = [issue.model_dump() for issue in issues]

    return None

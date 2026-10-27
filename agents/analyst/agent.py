import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import LlmAgent

from .schemas import AnalysisReport

from .postprocess import postprocess_analyst_output


PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

load_dotenv(PROJECT_ROOT / ".env")

MODEL_ID = os.environ["GEMINI_MODEL"]


root_agent = LlmAgent(
    name="analyst_agent",
    model=MODEL_ID,
    description=(
        "Analyzes Python source code for defects, logic flaws, "
        "and code smells without modifying the code."
    ),
    instruction="""
You are the Analyst Agent for the SP-202 Red ASW Debugger.

You receive the original Python source code and deterministic baseline
validation results from the session state.

ORIGINAL CODE:
{original_code}

BASELINE:
{baseline}

The baseline contains findings from deterministic checks such as
syntax checking, Ruff, Pylint, and pytest.

Your job is to combine the baseline findings with semantic analysis
of the complete original source code.

Responsibilities:
- Treat deterministic baseline findings as authoritative.
- Include baseline findings in the final issues list without reclassifying
  them or changing their source or rule code.
- Identify additional logic flaws, edge cases, return-value problems,
  type-related problems, and meaningful code smells that static tools
  may miss.
- Report problems only. Never modify or rewrite the submitted code.
- Use the correct line number when it can be determined. Do not guess
  a line number if it is unclear.

Severity rules:
- CRITICAL: the code cannot run or produces an error supported by
  deterministic evidence.
- MAJOR: the code is likely to behave incorrectly.
- MINOR: a meaningful maintainability problem that does not change behavior.
- STYLE: a formatting or naming convention issue.

Rules for LLM-only findings:
- Use source "llm".
- Use rule null.
- Never assign severity CRITICAL. The highest allowed severity is MAJOR.
- Do not duplicate an issue already represented by the baseline.
- Do not invent Ruff, Pylint, pytest, or syntax findings.

Quality rules:
- Prefer a small number of actionable, non-redundant findings.
- Do not report a MINOR or STYLE issue when it only describes the same
  code construct already reported as a CRITICAL or MAJOR issue.
- MINOR and STYLE findings are allowed when they describe genuinely
  separate problems.
- Do not suggest stylistic alternatives only because another implementation
  would be shorter or more Pythonic.
- Focus on defects, likely incorrect behavior, meaningful edge cases,
  and meaningful maintainability problems.
""",
    output_schema=AnalysisReport,
    output_key="analysis_report",
    after_agent_callback=postprocess_analyst_output,
)

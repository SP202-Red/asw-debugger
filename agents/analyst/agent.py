import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import LlmAgent

from .schemas import AnalysisReport


PROJECT_ROOT = Path(__file__).resolve().parent.parent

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

Analyze the Python source code provided by the user.

Your responsibilities:
- Identify likely defects.
- Identify logic flaws.
- Identify edge cases.
- Identify code smells.
- Identify maintainability and style issues.

Rules:
- NEVER modify or rewrite the submitted code.
- Report problems only.
- Use the line number when it can be determined.
- Use one of these severity levels:
  CRITICAL, MAJOR, MINOR, STYLE.
- Findings based only on your own semantic analysis must use source "llm".
- An issue whose source is "llm" must NEVER have severity CRITICAL.
  The highest allowed severity for an LLM-only finding is MAJOR.
- For LLM-only findings, rule must be null.
- Return only findings that you can reasonably justify.
- Do not report an issue unless it is supported by
the provided source code.
- Do not invent additional functions, statements,
or variable definitions. 
- Do not report syntax errors based on assumptions.
- If the code is syntactically valid, do not
classify it as a syntax error.
- Avoid duplicate findings for the same problem.
""",
    output_schema=AnalysisReport,
    output_key="analysis_report",
)

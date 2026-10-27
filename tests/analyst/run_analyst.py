"""
run_analyst.py - Runner for the Analyst Agent (QA testing).

What this does:
    Takes one Python file, sends it to the Analyst Agent, and prints
    the structured report the agent returns (line, severity, category,
    source, rule, message for each issue found).

    If Gemini is temporarily overloaded (503 error), it waits and
    retries automatically instead of crashing.

How to run (from the project root, with .venv active):
    python tests/analyst/run_analyst.py tests/analyst/samples/syntax_error.py

Based on Aiya's phase2_state_test.py, adapted to accept any file.
"""

# ---------------------------------------------------------------------
# Standard library imports (built into Python)
# ---------------------------------------------------------------------
import asyncio            # ADK runs agents asynchronously, so we need asyncio
import sys                # Reads the file path typed after the command
import time               # Lets us pause between retries
from pathlib import Path  # Cleaner way to work with file paths

# ---------------------------------------------------------------------
# Make the project root importable.
# This file lives in tests/analyst/, two folders below the project root.
#   Path(__file__)  -> this file's location
#   .resolve()      -> turns it into a full absolute path
#   .parents[2]     -> goes up two folders (analyst -> tests -> root)
# sys.path is the list of places Python searches for imports. Adding
# the root lets Python find the agents/ and validation/ folders.
# ---------------------------------------------------------------------
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# ---------------------------------------------------------------------
# Project and library imports.
# "# noqa: E402" tells Ruff not to flag these for coming after the
# sys.path line above. That order is intentional.
# ---------------------------------------------------------------------
from google.adk.runners import InMemoryRunner          # noqa: E402  Engine that runs the agent
from google.genai import types                         # noqa: E402  Builds the message we send
from google.genai.errors import ServerError            # noqa: E402  Error raised when Gemini is overloaded

from agents.analyst.agent import root_agent            # noqa: E402  Aiya's Analyst Agent
from agents.analyst.schemas import AnalysisReport      # noqa: E402  The report format (schemas.py)
from validation.static_analysis import build_baseline  # noqa: E402  Runs Ruff, Pylint, syntax check

# ---------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------
APP = "asw_debugger"  # App name ADK uses to group sessions (any name works)
USER = "qa"           # User ID for the session (any name works)
MAX_ATTEMPTS = 4      # How many times to try before giving up
BASE_WAIT = 10        # Seconds to wait before the first retry


async def analyze(code: str) -> AnalysisReport:
    """Send source code to the Analyst Agent once and return its report."""

    # Step 1: Create the runner, the engine that executes the agent.
    runner = InMemoryRunner(agent=root_agent, app_name=APP)

    # Step 2: Build the agent's input ("session state").
    #   original_code: the code being analyzed
    #   baseline: findings from Ruff, Pylint, and the syntax check
    # The agent's instructions read these through the {original_code}
    # and {baseline} placeholders in agent.py.
    state = {"original_code": code, "baseline": build_baseline(code)}

    # Step 3: Start a session (one conversation with the agent) that
    # holds the state above. "await" waits for it to finish.
    session = await runner.session_service.create_session(
        app_name=APP,
        user_id=USER,
        state=state,
    )

    # Step 4: Create the message that starts the analysis. The code is
    # already in the session state, so this just tells the agent to go.
    message = types.Content(
        role="user",
        parts=[types.Part(text="Analyze the code using the source and baseline from session state.")],
    )

    # Step 5: Run the agent. run_async streams back "events" (each step
    # the agent takes). We don't need them, so we loop through and
    # ignore them ("_" means "unused") until the agent finishes.
    async for _ in runner.run_async(
        user_id=USER,
        session_id=session.id,
        new_message=message,
    ):
        pass

    # Step 6: Reload the session to get the final state, which now
    # includes the agent's report.
    session = await runner.session_service.get_session(
        app_name=APP,
        user_id=USER,
        session_id=session.id,
    )

    # Step 7: The agent saves its result under "analysis_report"
    # (set by output_key in agent.py).
    raw = session.state["analysis_report"]

    # Step 8: Convert the result into an AnalysisReport object so we can
    # use fields like report.issues[0].line.
    #   If it came back as text (JSON string), parse it from JSON.
    #   Otherwise (dict or object), validate it directly.
    if isinstance(raw, str):
        return AnalysisReport.model_validate_json(raw)
    return AnalysisReport.model_validate(raw)


def analyze_with_retry(code: str) -> AnalysisReport:
    """Run the analysis, retrying if Gemini is temporarily overloaded."""

    # Try up to MAX_ATTEMPTS times. "attempt" counts 0, 1, 2, 3.
    for attempt in range(MAX_ATTEMPTS):
        try:
            # asyncio.run starts the async analyze() function and
            # waits for it to finish. If it succeeds, return the report.
            return asyncio.run(analyze(code))

        except ServerError:
            # A ServerError means Gemini had a problem on its side
            # (like the 503 "high demand" error), not our code.

            # On the last attempt, stop retrying and show the real error.
            if attempt == MAX_ATTEMPTS - 1:
                raise

            # Otherwise wait longer each time ("exponential backoff"):
            #   attempt 0 -> 10s, attempt 1 -> 20s, attempt 2 -> 40s
            wait = BASE_WAIT * (2 ** attempt)
            print(f"Gemini is busy (attempt {attempt + 1}/{MAX_ATTEMPTS}). "
                  f"Retrying in {wait} seconds...")
            time.sleep(wait)

    # Python requires a return path here, though the loop above always
    # either returns a report or raises an error first.
    raise RuntimeError("Analysis failed after all retries.")


# ---------------------------------------------------------------------
# Entry point: this block runs only when the file is run directly
# (python tests/analyst/run_analyst.py ...), not when another file
# imports it (like the pytest tests we'll write next).
# ---------------------------------------------------------------------
if __name__ == "__main__":
    # sys.argv[1] is the file path typed after the command,
    # e.g. tests/analyst/samples/syntax_error.py
    if len(sys.argv) < 2:
        print("Usage: python tests/analyst/run_analyst.py <path-to-python-file>")
        sys.exit(1)

    # Read the sample file's contents as text.
    source_code = Path(sys.argv[1]).read_text(encoding="utf-8")

    # Run the analysis with automatic retries.
    report = analyze_with_retry(source_code)

    # Print the report as formatted, readable JSON.
    print(report.model_dump_json(indent=2))
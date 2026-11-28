# agents/pipeline.py
"""Full pipeline: Analyst, then Fixer/Validator loop, then Documenter."""

from typing import Any

from google.adk.agents import SequentialAgent

from agents.analyst.agent import root_agent as analyst
from agents.documenter.agent import documenter
from agents.repair_loop import initial_state, repair_loop

pipeline = SequentialAgent(
    name="sp202_pipeline",
    description="Analyst, then repair loop, then Documenter.",
    sub_agents=[analyst, repair_loop, documenter],
)


def pipeline_initial_state(original_code: str, baseline: dict[str, Any]) -> dict:
    """Seed state for a full run. The Analyst overwrites analysis_issues."""
    state = initial_state(original_code, [])
    state["baseline"] = baseline
    return state
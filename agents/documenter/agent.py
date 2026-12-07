# agents/documenter/agent.py
"""Documenter agent: documents the final code after the repair loop ends."""

from google.adk.agents import LlmAgent
from google.adk.agents.readonly_context import ReadonlyContext

from agents.fixer.config import get_model_id
from agents.fixer.state_keys import STATE_DOCUMENTATION_REPORT
from .postprocess import postprocess_documenter_output
from .prompt import build_documenter_instruction
from .schemas import DocumentationResult


def _documenter_instruction(context: ReadonlyContext) -> str:
    """Build the instruction from the current session state."""
    return build_documenter_instruction(context.state)


documenter = LlmAgent(
    name="documenter",
    model=get_model_id(),
    description="Generates docstrings, README content and a change summary.",
    instruction=_documenter_instruction,
    include_contents="none",
    output_schema=DocumentationResult,
    output_key=STATE_DOCUMENTATION_REPORT,
    after_agent_callback=postprocess_documenter_output,
)
# agents/fixer/agent.py
"""Fixer agent: proposes one repair attempt per loop iteration."""

from google.adk.agents import LlmAgent
from google.adk.agents.readonly_context import ReadonlyContext

from .config import get_model_id
from .postprocess import postprocess_fixer_output
from .prompt import build_fixer_instruction
from .state_keys import STATE_CANDIDATE


def _fixer_instruction(context: ReadonlyContext) -> str:
    """Build the instruction from the current session state."""
    return build_fixer_instruction(context.state)


fixer = LlmAgent(
    name="fixer",
    model=get_model_id(),
    description="Proposes a minimal repair for the code in session state.",
    instruction=_fixer_instruction,
    include_contents="none",
    output_key=STATE_CANDIDATE,
    after_agent_callback=postprocess_fixer_output,
)
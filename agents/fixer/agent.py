# agents/fixer/agent.py
"""Fixer agent: proposes one repair attempt per loop iteration."""

from google.adk.agents import LlmAgent
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.models import Gemini
from google.genai import types

from .config import get_model_id
from .postprocess import postprocess_fixer_output
from .prompt import build_fixer_instruction
from .state_keys import STATE_CANDIDATE


def _fixer_instruction(context: ReadonlyContext) -> str:
    """Build the instruction from the current session state."""
    return build_fixer_instruction(context.state)


fixer = LlmAgent(
    name="fixer",
    # Back off and retry on 429/503 so transient demand spikes don't abort the loop.
    model=Gemini(
        model=get_model_id(),
        retry_options=types.HttpRetryOptions(
            attempts=6, initial_delay=2.0, max_delay=60.0, exp_base=2.0,
            http_status_codes=[429, 500, 502, 503, 504],
        ),
    ),
    description="Proposes a minimal repair for the code in session state.",
    instruction=_fixer_instruction,
    include_contents="none",
    output_key=STATE_CANDIDATE,
    after_agent_callback=postprocess_fixer_output,
)
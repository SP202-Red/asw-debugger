"""Agent that iteratively fixes code using validator feedback."""

from google.adk.agents import LlmAgent
from google.adk.tools.tool_context import ToolContext
from google.adk.agents.callback_context import CallbackContext

#--- State Keys ---
STATE_CURRENT_CODE = "current code"
STATE_ISSUES = "analysis_issues"
STATE_FEEDBACK = "validation_feedback"
STATE_ITERATION = "iteration"
STATE_CANDIDATE = "candidate_code"
# Exact phrase the validator uses to signal completion
COMPLETION_PHRASE = "No major issues found"
GEMINI_MODEL = "gemini-3.8-flash"
FIXER_INSTRUCTION = f"""
    You are a senior software engineer repairing Python code.

    Attempt number: {{{STATE_ITERATION}}}

    Current code:
    {{{STATE_CURRENT_CODE}}}

    Issues from analysis:
    {{{STATE_ISSUES}}}

    Latest validation feedback (may be empty on attempt 1):
    {{{STATE_FEEDBACK}?}}

    **Task:**
    Apply the smallest change that resolves the listed issues while preserving intended behavior. Do not refactor unrelated code.
    Output ONLY the complete corrected Python code, with no explanations.

    Do not add explanations. Either output the fixed code OR call the exit_loop function.
    """

# --- Tool Definition ---
def exit_loop(tool_context: ToolContext):
    """Call this function ONLY when the validation indicates no further changes are needed, signaling the iterative process should end."""
    print(f"  [Tool Call] exit_loop triggered by {tool_context.agent_name}")
    tool_context.actions.escalate = True
    tool_context.actions.skip_summarization = True
    # Return empty dict as tools should typically return JSON-serializable output
    return {}

# --- Before Agent Callback ---
def update_initial_topic_state(callback_context: CallbackContext):
    """Ensure 'initial_topic' is set in state before pipeline starts."""
    callback_context.state["initial_topic"] = callback_context.state.get(
        "initial_topic", "fixing a code snippet"
    )


fixer = LlmAgent(
    name="fixer",
    model=GEMINI_MODEL,
    instruction=FIXER_INSTRUCTION,
    description="Proposes a minimal repair given issues and validation feedback.",
    output_key=STATE_CANDIDATE,
    tools=[exit_loop],
    before_agent_callback=update_initial_topic_state,
)

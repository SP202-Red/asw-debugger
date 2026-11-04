# Comprehensive list of 11 test scenarios for Fixer Agent validation task.
# Structurally aligned with the ASW project architectures.

import os
from pathlib import Path
import pytest
from unittest.mock import MagicMock, patch

from google.adk.agents.callback_context import CallbackContext
from google.adk.agents.readonly_context import ReadonlyContext

# Replicate the project root mapping used across your pipeline agents
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
from dotenv import load_dotenv
load_dotenv(PROJECT_ROOT / ".env")

# Core modules under test imported from your exact codebase setup
from agents.fixer.agent import fixer, _fixer_instruction
from agents.fixer.config import get_model_id
from agents.fixer.postprocess import postprocess_fixer_output, apply_fixer_output, extract_code
from agents.fixer.prompt import build_fixer_instruction, format_issues, format_feedback
from agents.fixer.state_keys import (
    STATE_ORIGINAL_CODE,
    STATE_CURRENT_CODE,
    STATE_FEEDBACK,
    STATE_CANDIDATE,
    STATE_ITERATION,
    STATE_ISSUES,
)


# =====================================================================
# 1. CONFIGURATION & CONTRACT BOUNDARIES (Scenarios 1-3)
# =====================================================================

def test_scenario_1_model_id_resolution_success(monkeypatch):
    """Scenario 1: Happy Path - Verifies successful extraction of the default model."""
    # Patch load_dotenv inside config to prevent reading the actual local disk .env file
    with patch("agents.fixer.config.load_dotenv") as mock_load:
        monkeypatch.setenv("GEMINI_MODEL", "gemini-3.8-flash")
        assert get_model_id() == "gemini-3.8-flash"


def test_scenario_2_model_id_missing_raises_runtime_error(monkeypatch):
    """Scenario 2: Edge Case - Ensures runtime crash protection if configuration is absent."""
    with patch("agents.fixer.config.load_dotenv"):
        monkeypatch.delenv("GEMINI_MODEL", raising=False)
        with pytest.raises(RuntimeError) as exc:
            get_model_id()
        assert "GEMINI_MODEL is not set" in str(exc.value)


def test_scenario_3_agent_metadata_contract():
    """Scenario 3: Framework - Enforces ADK agent compliance criteria for pipeline integration."""
    assert fixer.name == "fixer"
    assert fixer.output_key == STATE_CANDIDATE
    assert fixer.include_contents == "none"


# =====================================================================
# 2. STATE INTERFACE & PROMPT LAYOUT (Scenarios 4-6)
# =====================================================================

def test_scenario_4_instruction_builder_missing_code_raises_value_error():
    """Scenario 4: Validation Path - Raises ValueError when missing both original and current code."""
    empty_state = {STATE_FEEDBACK: "No code provided"}
    with pytest.raises(ValueError) as exc:
        build_fixer_instruction(empty_state)
    assert "Session state needs" in str(exc.value)


def test_scenario_5_instruction_builder_severity_sorting():
    """Scenario 5: Ordering Path - Verifies issues are cleanly sorted by severity ranking."""
    state = {
        STATE_ORIGINAL_CODE: "def broken(): pass",
        STATE_ISSUES: [
            {"id": "E1", "severity": "STYLE", "message": "bad space", "line": 2},
            {"id": "E2", "severity": "CRITICAL", "message": "crash", "line": 1},
            {"id": "E3", "severity": "MAJOR", "message": "logic error", "line": 3},
        ]
    }
    prompt = build_fixer_instruction(state)

    # Assert line markers order correctly inside prompt block (CRITICAL -> MAJOR -> STYLE)
    idx_critical = prompt.index("- E2 [CRITICAL]")
    idx_major = prompt.index("- E3 [MAJOR]")
    idx_style = prompt.index("- E1 [STYLE]")

    assert idx_critical < idx_major < idx_style


def test_scenario_6_structured_feedback_serialization():
    """Scenario 6: Format Check - Assures tool validation details serialize cleanly for instructions."""
    structured_data = {"test_failures": ["test_logic_bug"], "exit_code": 1}
    formatted = format_feedback(structured_data)
    assert '"test_failures":' in formatted


# =====================================================================
# 3. TEXT EXTRACTION STRATEGIES (Scenarios 7-9)
# =====================================================================

def test_scenario_7_longest_block_window_selection():
    """Scenario 7: Robustness - Selects the correct code block when multiple blocks exist."""
    mixed_response = (
        "Draft example:\n```python\nx = 1\n```\n"
        "Actual function fix:\n```python\ndef calculated_total():\n    pass\n```"
    )
    assert extract_code(mixed_response) == "def calculated_total():\n    pass"


def test_scenario_8_unterminated_code_block_parsing():
    """Scenario 8: Edge Case - Strips opening frames securely if tokens truncate mid-stream."""
    unterminated = "```python\ndef calculated_total():\n    return True"
    assert extract_code(unterminated) == "def calculated_total():\n    return True"


def test_scenario_9_raw_bare_code_extraction():
    """Scenario 9: Pass-through - Handles raw text inputs gracefully if fences are missing."""
    bare_input = "  def fix_logic(): pass  "
    assert extract_code(bare_input) == "def fix_logic(): pass"


# =====================================================================
# 4. MUTATION & CALLBACK LIFECYCLE (Scenarios 10-11)
# =====================================================================

def test_scenario_10_sequential_iteration_step_increment():
    """Scenario 10: State Control - Confirms repair counters increment correctly."""
    state = {STATE_CANDIDATE: "def run(): pass", STATE_ITERATION: 2}
    apply_fixer_output(state)
    assert state[STATE_ITERATION] == 3


def test_scenario_11_callback_delegates_to_state_mutator():
    """Scenario 11: Framework Hook - Validates ADK after-agent callback interface execution."""
    mock_context = MagicMock(spec=CallbackContext)
    mock_context.state = {
        STATE_CANDIDATE: "```python\nprint('fixed')\n```",
        STATE_ITERATION: 0
    }
    postprocess_fixer_output(mock_context)
    assert mock_context.state[STATE_ITERATION] == 1

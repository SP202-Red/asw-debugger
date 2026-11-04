# agents/fixer/postprocess.py
"""Normalises the Fixer's output and advances the attempt counter."""

import logging
import re
from collections.abc import MutableMapping
from typing import Any

from google.adk.agents.callback_context import CallbackContext

from .state_keys import STATE_CANDIDATE, STATE_ITERATION

logger = logging.getLogger(__name__)

_FENCE = "`" * 3
_CLOSED_BLOCK_RE = re.compile(rf"{_FENCE}[A-Za-z]*[ \t]*\n(.*?){_FENCE}", re.DOTALL)
_OPEN_FENCE_RE = re.compile(rf"^{_FENCE}[A-Za-z]*[ \t]*\n")


def extract_code(text: str) -> str:
    """Return bare Python source from a model response.

    Handles fenced blocks (with or without a language tag), prose around a
    block, and an unterminated opening fence. With several fenced blocks the
    longest wins. Text without a fence is returned stripped.
    """
    stripped = text.strip()
    blocks = _CLOSED_BLOCK_RE.findall(stripped)
    if blocks:
        return max(blocks, key=len).strip("\n")
    return _OPEN_FENCE_RE.sub("", stripped, count=1).strip("\n")


def apply_fixer_output(state: MutableMapping[str, Any]) -> None:
    """Clean candidate_code in place and increment the attempt counter."""
    raw = state.get(STATE_CANDIDATE)
    candidate = extract_code(raw) if isinstance(raw, str) else ""
    if not candidate:
        logger.warning("Fixer produced no usable code; validation should fail.")
    state[STATE_CANDIDATE] = candidate
    state[STATE_ITERATION] = int(state.get(STATE_ITERATION, 0)) + 1
    logger.info(
        "Fixer attempt %d finished (%d chars).", state[STATE_ITERATION], len(candidate)
    )


def postprocess_fixer_output(callback_context: CallbackContext) -> None:
    """after_agent_callback: delegate to apply_fixer_output."""
    apply_fixer_output(callback_context.state)
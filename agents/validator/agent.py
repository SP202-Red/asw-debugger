# agents/validator/agent.py
"""Validator agent: checks each candidate and ends the loop deterministically."""

import asyncio
import logging
from collections.abc import AsyncGenerator

from google.adk.agents import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions

from agents.fixer.state_keys import STATE_CANDIDATE
from .checks import validate_candidate
from .decision import build_update

logger = logging.getLogger(__name__)


class ValidatorAgent(BaseAgent):
    """Runs deterministic checks on candidate_code; no LLM is involved."""

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        state = ctx.session.state
        result = await asyncio.to_thread(
            validate_candidate, state.get(STATE_CANDIDATE) or ""
        )
        update, stop = build_update(state, result)
        logger.info("Validation passed=%s stop=%s findings=%d",
                    result.passed, stop, len(result.findings))
        yield Event(
            author=self.name,
            actions=EventActions(state_delta=update, escalate=stop),
        )


validator = ValidatorAgent(
    name="validator",
    description="Deterministically validates the Fixer's candidate and ends the loop.",
)
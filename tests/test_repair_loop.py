"""Offline end-to-end tests of the repair loop using a scripted fake LLM.

The real Fixer (prompt, callbacks) and Validator run unchanged; only the model
call is replaced, so these tests need no network or API key.
"""

import asyncio
from collections.abc import AsyncGenerator

import pytest
from google.adk.models.base_llm import BaseLlm, LlmCapabilities
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agents.fixer.agent import fixer
from agents.repair_loop import initial_state, repair_loop

BROKEN = "def total(xs):\n    return sum(xz)\n"
FIXED = "def total(xs):\n    return sum(xs)\n"
ISSUES = [{"id": "ISS-001", "line": 2, "symbol": "xz", "severity": "CRITICAL",
           "category": "name", "source": "ruff", "rule": "F821",
           "message": "Undefined name `xz`"}]


class ScriptedLlm(BaseLlm):
    """Returns canned replies in order and records each prompt it receives."""

    replies: list[str]
    prompts: list[str] = []

    @property
    def capabilities(self) -> LlmCapabilities:
        return LlmCapabilities(output_schema_and_tools=False)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        self.prompts.append(str(llm_request.config.system_instruction))
        text = self.replies[len(self.prompts) - 1]
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))


@pytest.fixture(autouse=True)
def restore_model():
    original = fixer.model
    yield
    fixer.model = original


def run_loop(replies: list[str]) -> tuple[dict, ScriptedLlm]:
    """Run the loop on BROKEN with scripted replies; return final state and the fake."""
    llm = ScriptedLlm(model="scripted", replies=replies, prompts=[])
    fixer.model = llm

    async def go() -> dict:
        sessions = InMemorySessionService()
        runner = Runner(agent=repair_loop, app_name="t", session_service=sessions)
        await sessions.create_session(app_name="t", user_id="u", session_id="s",
                                      state=initial_state(BROKEN, ISSUES))
        msg = types.Content(role="user", parts=[types.Part(text="Fix the code.")])
        async for _ in runner.run_async(user_id="u", session_id="s", new_message=msg):
            pass
        session = await sessions.get_session(app_name="t", user_id="u", session_id="s")
        return dict(session.state)

    return asyncio.run(go()), llm


def test_fixed_on_first_attempt_strips_fences():
    state, llm = run_loop([f"Here you go:\n```python\n{FIXED}```\n"])
    assert state["status"] == "FIXED"
    assert state["iteration"] == 1
    assert state["final_code"] == FIXED.rstrip("\n")
    assert len(llm.prompts) == 1
    assert "ISS-001" in llm.prompts[0] and BROKEN.strip() in llm.prompts[0]


def test_failed_attempt_feeds_validator_feedback_into_next_prompt():
    state, llm = run_loop([BROKEN, FIXED])
    assert state["status"] == "FIXED"
    assert state["iteration"] == 2
    assert [a["passed"] for a in state["attempt_history"]] == [False, True]
    assert "Attempt 1 failed validation" in llm.prompts[1]
    assert "F821" in llm.prompts[1]


def test_gives_up_after_max_attempts():
    state, llm = run_loop([BROKEN, BROKEN, BROKEN, FIXED])
    assert state["status"] == "UNRESOLVED"
    assert state["iteration"] == 3
    assert len(llm.prompts) == 3  # the fourth reply is never requested


def test_empty_reply_counts_as_failed_attempt():
    state, _ = run_loop(["", FIXED])
    assert state["status"] == "FIXED"
    assert state["attempt_history"][0]["passed"] is False

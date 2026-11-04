from collections.abc import AsyncGenerator

from google.adk.agents import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions

from agents.analyst.agent import root_agent as analyst_agent
from agents.repair_loop import repair_loop

from agents.fixer.config import MAX_REPAIR_ATTEMPTS

from agents.fixer.state_keys import (
    STATE_ATTEMPT_HISTORY,
    STATE_CURRENT_CODE,
    STATE_FEEDBACK,
    STATE_FINAL_CODE,
    STATE_ITERATION,
    STATE_MAX_ITERATIONS,
    STATE_ORIGINAL_CODE,
    STATE_STATUS,
    STATUS_IN_PROGRESS,
    STATUS_NO_ISSUES_FOUND,
)


class ASWPipelineAgent(BaseAgent):
    """
    Flow:
        Analyst
        -> check for CRITICAL/MAJOR issues
        -> Fixer/Validator repair loop if needed
        -> final result
    """

    async def _run_async_impl(
        self,
        ctx: InvocationContext,
    ) -> AsyncGenerator[Event, None]:

        # 1. Run Analyst Agent

        analyst = self.find_agent("analyst_agent")

        if analyst is None:
            raise RuntimeError("Analyst Agent was not found in the pipeline.")

        async for event in analyst.run_async(ctx):
            yield event

        # 2. Read final Analyst issues from shared session state

        issues = ctx.session.state.get(
            "analysis_issues",
            [],
        )

        serious_issues = [
            issue for issue in issues if issue.get("severity") in {"CRITICAL", "MAJOR"}
        ]

        original_code = ctx.session.state.get(
            STATE_ORIGINAL_CODE,
            "",
        )

        # 3. If there are no CRITICAL or MAJOR issues,
        #    skip the Fixer completely.

        if not serious_issues:
            yield Event(
                author=self.name,
                actions=EventActions(
                    state_delta={
                        STATE_STATUS: STATUS_NO_ISSUES_FOUND,
                        STATE_CURRENT_CODE: original_code,
                        STATE_FINAL_CODE: original_code,
                        STATE_ITERATION: 0,
                        STATE_ATTEMPT_HISTORY: [],
                        STATE_FEEDBACK: "",
                    }
                ),
            )

            return

        # 4. Prepare state for Fixer/Validator loop

        yield Event(
            author=self.name,
            actions=EventActions(
                state_delta={
                    STATE_CURRENT_CODE: original_code,
                    STATE_ITERATION: 0,
                    STATE_MAX_ITERATIONS: MAX_REPAIR_ATTEMPTS,
                    STATE_ATTEMPT_HISTORY: [],
                    STATE_FEEDBACK: "",
                    STATE_STATUS: STATUS_IN_PROGRESS,
                }
            ),
        )

        # 5. Run repair loop

        loop = self.find_agent("repair_loop")

        if loop is None:
            raise RuntimeError("Repair Loop was not found in the pipeline.")

        async for event in loop.run_async(ctx):
            yield event


root_agent = ASWPipelineAgent(
    name="asw_debugger_pipeline",
    description=(
        "Runs the Analyst Agent and conditionally runs the Fixer/Validator repair loop."
    ),
    sub_agents=[
        analyst_agent,
        repair_loop,
    ],
)

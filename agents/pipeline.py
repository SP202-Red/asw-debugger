from collections.abc import AsyncGenerator

from google.adk.agents import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions

from agents.analyst.agent import root_agent as analyst_agent
from agents.documenter.agent import documenter
from agents.repair_loop import repair_loop

from agents.fixer.config import MAX_REPAIR_ATTEMPTS

from agents.fixer.state_keys import (
    STATE_ATTEMPT_HISTORY,
    STATE_CURRENT_CODE,
    STATE_FEEDBACK,
    STATE_FINAL_CODE,
    STATE_ISSUES,
    STATE_ITERATION,
    STATE_MAX_ITERATIONS,
    STATE_ORIGINAL_CODE,
    STATE_STATUS,
    STATUS_IN_PROGRESS,
    STATUS_NO_ISSUES_FOUND,
    STATUS_FIXED,
    STATUS_UNRESOLVED,
)


class ASWPipelineAgent(BaseAgent):
    """
    Main ASW Debugger and Documenter pipeline.

    Flow:
        Analyst
        -> check for CRITICAL/MAJOR issues
        -> conditional Fixer/Validator repair loop
        -> Documentation Agent
        -> final results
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

        # 2. Read final Analyst issues

        issues = ctx.session.state.get(STATE_ISSUES)

        if not isinstance(issues, list):
            raise RuntimeError("Analyst Agent did not produce a valid issues list.")

        serious_issues = [
            issue for issue in issues if issue.get("severity") in {"CRITICAL", "MAJOR"}
        ]

        original_code = ctx.session.state.get(
            STATE_ORIGINAL_CODE,
            "",
        )

        # 3. Skip repair if no serious issues were found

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

        # 4. Otherwise, run the Fixer/Validator repair loop

        else:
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

            loop = self.find_agent("repair_loop")

            if loop is None:
                raise RuntimeError("Repair Loop was not found in the pipeline.")

            async for event in loop.run_async(ctx):
                yield event

        # 5. Verify the final repair status

        status = ctx.session.state.get(STATE_STATUS)

        if status not in {
            STATUS_FIXED,
            STATUS_NO_ISSUES_FOUND,
            STATUS_UNRESOLVED,
        }:
            raise RuntimeError(f"Unexpected pipeline status: {status}")

        # 6. Run Documentation Agent

        documentation_agent = self.find_agent("documenter")

        if documentation_agent is None:
            raise RuntimeError("Documentation Agent was not found in the pipeline.")

        async for event in documentation_agent.run_async(ctx):
            yield event


root_agent = ASWPipelineAgent(
    name="asw_debugger_pipeline",
    description=(
        "Analyzes Python code, conditionally repairs serious "
        "issues, validates repairs, and generates documentation."
    ),
    sub_agents=[
        analyst_agent,
        repair_loop,
        documenter,
    ],
)

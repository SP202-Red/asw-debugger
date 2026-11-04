import asyncio
import json

from google.adk.runners import InMemoryRunner
from google.genai import types

from agents.pipeline import root_agent
from validation.static_analysis import build_baseline


APP_NAME = "agents"
USER_ID = "aiya_integration_test"


ORIGINAL_CODE = """def add_numbers(a, b):
    return a + b
"""


async def main():

    baseline = build_baseline(ORIGINAL_CODE)

    print("\n===== ORIGINAL CODE =====")
    print(ORIGINAL_CODE)

    print("\n===== BASELINE =====")
    print(
        json.dumps(
            baseline,
            indent=2,
            default=str,
        )
    )

    runner = InMemoryRunner(
        agent=root_agent,
        app_name=APP_NAME,
    )

    session = await runner.session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        state={
            "original_code": ORIGINAL_CODE,
            "baseline": baseline,
        },
    )

    message = types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Analyze the Python code from session state "
                    "and repair it if necessary."
                )
            )
        ],
    )

    async for _ in runner.run_async(
        user_id=USER_ID,
        session_id=session.id,
        new_message=message,
    ):
        pass

    updated_session = await runner.session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session.id,
    )

    state = updated_session.state

    print("\n===== ANALYSIS ISSUES =====")
    print(
        json.dumps(
            state.get("analysis_issues", []),
            indent=2,
            default=str,
        )
    )

    print("\n===== STATUS =====")
    print(
        state.get(
            "status",
            "NO STATUS",
        )
    )

    print("\n===== FINAL CODE =====")
    print(
        state.get(
            "final_code",
            "NO FINAL CODE",
        )
    )

    print("\n===== ATTEMPT HISTORY =====")
    print(
        json.dumps(
            state.get("attempt_history", []),
            indent=2,
            default=str,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())

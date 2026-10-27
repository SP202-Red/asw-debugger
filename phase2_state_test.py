import asyncio
import json

from google.adk.runners import InMemoryRunner
from google.genai import types

from agents.analyst.agent import root_agent

from validation.static_analysis import build_baseline


APP_NAME = "asw_debugger"
USER_ID = "aiya_test"


ORIGINAL_CODE = """def is_even(number):
    if number % 2 == 0:
        return False
    return True
"""

REAL_BASELINE = build_baseline(ORIGINAL_CODE)


async def main():
    runner = InMemoryRunner(
        agent=root_agent,
        app_name=APP_NAME,
    )

    session = await runner.session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        state={
            "original_code": ORIGINAL_CODE,
            "baseline": REAL_BASELINE,
        },
    )

    message = types.Content(
        role="user",
        parts=[
            types.Part(
                text="Analyze the code using the source and baseline from session state."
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

    print("\nFINAL SESSION STATE:")
    print(
        json.dumps(
            updated_session.state,
            indent=2,
            default=str,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())

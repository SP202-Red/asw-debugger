import asyncio
import json

from google.adk.runners import InMemoryRunner
from google.genai import types

from agents.analyst.agent import root_agent


APP_NAME = "asw_debugger"
USER_ID = "aiya_test"


ORIGINAL_CODE = """def calculate_total(items):
    total = 0

    for i in range(len(items) + 1):
        totl += items[i]

    return total
"""


MOCK_BASELINE = {
    "syntax_ok": True,
    "findings": [
        {
            "line": 5,
            "symbol": "totl",
            "severity": "CRITICAL",
            "category": "name",
            "source": "ruff",
            "rule": "F821",
            "message": "Undefined name `totl`",
        }
    ],
}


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
            "baseline": MOCK_BASELINE,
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

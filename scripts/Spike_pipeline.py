# scripts/spike_pipeline.py
"""Manual end-to-end check. Requires GEMINI_MODEL and GOOGLE_API_KEY in .env."""

import asyncio

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agents.pipeline import pipeline, pipeline_initial_state

CODE = "def total(xs):\n    return sum(xz)\n"
BASELINE = {"findings": []}  # placeholder: no deterministic baseline step exists yet


async def main() -> None:
    sessions = InMemorySessionService()
    runner = Runner(agent=pipeline, app_name="spike", session_service=sessions)
    await sessions.create_session(app_name="spike", user_id="u", session_id="s",
                                  state=pipeline_initial_state(CODE, BASELINE))
    msg = types.Content(role="user", parts=[types.Part(text="Run the pipeline.")])
    async for event in runner.run_async(user_id="u", session_id="s", new_message=msg):
        print(event.author)
    state = (await sessions.get_session(app_name="spike", user_id="u", session_id="s")).state
    for key in ("analysis_issues", "status", "iteration", "documented_code",
                "documentation", "change_summary", "documentation_warnings"):
        print(f"\n== {key} ==\n{state.get(key)}")


asyncio.run(main())
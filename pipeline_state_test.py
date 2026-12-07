import argparse
import asyncio
import json

from google.adk.runners import InMemoryRunner
from google.genai import types

from agents.pipeline import root_agent
from agents.documenter.logic import logic_unchanged
from validation.static_analysis import build_baseline


APP_NAME = "agents"
USER_ID = "aiya_integration_test"


TEST_CASES = {
    "clean": """def add_numbers(a, b):
    return a + b
""",
    "bug": """def add_numbers(a, b):
    return a + c
""",
    "syntax": """def multiply(a, b)
    return a * b
""",
    "logic": """def calculate_total(items):
    total = 0

    for i in range(len(items) + 1):
        total += items[i]

    return total
""",
}


def print_section(title, value):

    print(f"\n===== {title} =====")

    if isinstance(value, (dict, list)):
        print(json.dumps(value, indent=2, default=str))
    else:
        print(value)


async def main(test_case: str):

    original_code = TEST_CASES[test_case]

    print_section("TEST CASE", test_case)
    print_section("ORIGINAL CODE", original_code)

    # 1. Deterministic baseline

    baseline = build_baseline(original_code)

    print_section("BASELINE", baseline)

    # 2. Create the ADK runner

    runner = InMemoryRunner(
        agent=root_agent,
        app_name=APP_NAME,
    )

    session = await runner.session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        state={
            "original_code": original_code,
            "baseline": baseline,
        },
    )

    message = types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Analyze the Python code from session state, "
                    "repair it if necessary, validate the result, "
                    "and generate documentation."
                )
            )
        ],
    )

    # 3. Run the complete pipeline

    print("\n===== PIPELINE EXECUTION =====")

    previous_author = None

    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session.id,
        new_message=message,
    ):
        if event.author != previous_author:
            print(f"Agent: {event.author}")
            previous_author = event.author

    # 4. Retrieve final state

    updated_session = await runner.session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session.id,
    )

    state = updated_session.state

    status = state.get("status", "UNKNOWN")
    final_code = state.get("final_code", "")
    documented_code = state.get("documented_code", "")
    attempts = state.get("attempt_history", [])
    documentation = state.get("documentation", "")
    warnings = state.get("documentation_warnings", [])

    # 5. Display all results

    print_section(
        "ANALYSIS ISSUES",
        state.get("analysis_issues", []),
    )

    print_section("STATUS", status)

    print_section("FINAL CODE", final_code)

    print_section("ATTEMPT HISTORY", attempts)

    print_section("DOCUMENTED CODE", documented_code)

    print_section("README DOCUMENTATION", documentation)

    print_section(
        "CHANGE SUMMARY",
        state.get("change_summary", ""),
    )

    print_section("DOCUMENTATION WARNINGS", warnings)

    # 6. Verify documentation safety

    print("\n===== INTEGRATION VERIFICATION =====")

    if status in {"FIXED", "NO_ISSUES_FOUND"}:
        preserved = logic_unchanged(
            final_code,
            documented_code,
        )

        print(f"Program logic preserved: {preserved}")
        print(f"README generated: {bool(documentation.strip())}")

        assert preserved, "Documentation changed program logic."
        assert documentation.strip(), "README was not generated."
        assert not warnings, f"Documentation warnings: {warnings}"

    elif status == "UNRESOLVED":
        assert documented_code == final_code
        assert not documentation.strip()

        print("Unresolved code correctly preserved.")

    else:
        raise AssertionError(f"Unexpected pipeline status: {status}")

    # 7. Verify expected workflow

    if test_case == "clean":
        assert status == "NO_ISSUES_FOUND"
        assert len(attempts) == 0
        assert final_code == original_code

        print("Fixer correctly skipped.")
        print("Original code correctly preserved.")

    elif test_case in {"bug", "syntax", "logic"}:
        assert status == "FIXED"
        assert 1 <= len(attempts) <= 3
        assert attempts[-1]["passed"]

        print("Repair loop completed successfully.")

    print("\n===== INTEGRATION TEST PASSED =====")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "test_case",
        choices=TEST_CASES.keys(),
        nargs="?",
        default="clean",
    )

    args = parser.parse_args()

    asyncio.run(main(args.test_case))

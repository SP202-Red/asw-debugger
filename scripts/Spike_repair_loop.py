# scripts/spike_repair_loop.py
"""Manual check of the loop. Requires GEMINI_MODEL and GOOGLE_API_KEY in .env."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agents.repair_loop import initial_state, repair_loop

# Three blocking bugs the Validator checks (missing import, `is` on a literal,
# near-miss name), one behavioral bug it cannot see (shared mutable default),
# and two minor issues the Fixer should leave alone or fix trivially.
CODE = '''\
import json


def load_orders(path):
    with open(path) as fh:
        return json.load(fh)


def summarize(orders, seen=[]):
    totals = defaultdict(float)
    for order in orders:
        if order["id"] in seen:
            continue
        seen.append(order["id"])
        if order.get("status") is "cancelled":
            continue
        qty = order["qty"]
        totals[order["customer"]] += qty * order["price"]
    return totals


def top_customer(totals):
    best = None
    for name, amount in totals.items():
        if best == None or amount > totals[best]:
            best = name
    return best


def report(path):
    orders = load_orders(path)
    totals = summarize(orders)
    discount = 0.1
    print(f"Top customer: {top_customer(total)}")
    return totals
'''
ISSUES = [
    {"id": "ISS-001", "line": 10, "symbol": "defaultdict", "severity": "CRITICAL",
     "category": "name", "source": "ruff", "rule": "F821",
     "message": "Undefined name `defaultdict`"},
    {"id": "ISS-002", "line": 15, "symbol": None, "severity": "CRITICAL",
     "category": "logic", "source": "ruff", "rule": "F632",
     "message": "Use `==` to compare constant literals"},
    {"id": "ISS-003", "line": 34, "symbol": "total", "severity": "CRITICAL",
     "category": "name", "source": "ruff", "rule": "F821",
     "message": "Undefined name `total`"},
    {"id": "ISS-004", "line": 9, "symbol": "seen", "severity": "MAJOR",
     "category": "logic", "source": "ruff", "rule": "B006",
     "message": "Mutable default `seen=[]` is shared across calls, so orders "
                "deduplicated in one call are silently skipped in later calls"},
    {"id": "ISS-005", "line": 25, "symbol": None, "severity": "MINOR",
     "category": "style", "source": "ruff", "rule": "E711",
     "message": "Comparison to `None` should be `is None`"},
    {"id": "ISS-006", "line": 33, "symbol": "discount", "severity": "STYLE",
     "category": "unused", "source": "ruff", "rule": "F841",
     "message": "Local variable `discount` is assigned to but never used"},
]


async def main() -> None:
    sessions = InMemorySessionService()
    runner = Runner(agent=repair_loop, app_name="spike", session_service=sessions)
    await sessions.create_session(app_name="spike", user_id="u", session_id="s",
                                  state=initial_state(CODE, ISSUES))
    msg = types.Content(role="user", parts=[types.Part(text="Fix the code.")])
    async for event in runner.run_async(user_id="u", session_id="s", new_message=msg):
        print(event.author, event.actions.escalate)
    final = await sessions.get_session(app_name="spike", user_id="u", session_id="s")
    for attempt in final.state.get("attempt_history", []):
        print(f"attempt {attempt['attempt']}: passed={attempt['passed']}",
              [f["message"] for f in attempt["findings"]])
    for key in ("status", "iteration"):
        print(key, "=", final.state.get(key))
    print("final_code:\n" + (final.state.get("final_code") or ""))


asyncio.run(main())
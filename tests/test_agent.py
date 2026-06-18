"""
Agent test — generates a daily plan using real WHOOP data and Claude.

Run with:
    .venv/bin/python tests/test_agent.py
"""
from dotenv import load_dotenv

load_dotenv()

from whoop_agent.agent import generate_daily_plan
from whoop_agent.client import WhoopClient
from whoop_agent.logger import log


def test_agent() -> None:
    log.info("Fetching WHOOP data...")
    client = WhoopClient()
    snapshot = client.get_daily_snapshot()
    
    log.info("Generating daily plan with Claude...")
    plan = generate_daily_plan(snapshot)
    
    log.info("━━━━━━━━━━━━━━━━  DAILY PLAN  ━━━━━━━━━━━━━━━━")
    print(plan)
    log.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")


if __name__ == "__main__":
    test_agent()

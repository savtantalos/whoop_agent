"""
Email test — generates a plan and sends it via Gmail.

Run with:
    .venv/bin/python tests/test_email.py
"""
from dotenv import load_dotenv

load_dotenv()

from whoop_agent.agent import generate_daily_plan
from whoop_agent.client import WhoopClient
from whoop_agent.logger import log
from whoop_agent.notifier import send_daily_plan_email


def test_email() -> None:
    log.info("Fetching WHOOP data...")
    client = WhoopClient()
    snapshot = client.get_daily_snapshot()
    
    log.info("Generating daily plan with Claude...")
    plan = generate_daily_plan(snapshot)
    
    log.info("Sending email...")
    send_daily_plan_email(plan)
    
    log.info("✅ Complete! Check your inbox.")


if __name__ == "__main__":
    test_email()

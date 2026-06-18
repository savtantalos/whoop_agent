#!/usr/bin/env python3
from dotenv import load_dotenv
load_dotenv()

from datetime import datetime
from whoop_agent.client import WhoopClient
from whoop_agent.agent import generate_daily_plan
from whoop_agent.notifier import send_daily_plan_email
from whoop_agent.logger import log
import os


def run_daily_plan():
    log.info("=" * 60)
    log.info(f"Starting daily plan generation - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    log.info("=" * 60)
    
    try:
        log.info("Fetching WHOOP data...")
        client = WhoopClient()
        snapshot = client.get_daily_snapshot()
        
        log.info("Generating AI-powered daily plan...")
        plan = generate_daily_plan(snapshot)
        
        log.info("\n" + "=" * 60)
        log.info("DAILY PLAN")
        log.info("=" * 60)
        print(plan)
        log.info("=" * 60)
        
        output_dir = "output"
        os.makedirs(output_dir, exist_ok=True)
        
        today = datetime.now().strftime("%Y-%m-%d")
        output_file = f"{output_dir}/plan_{today}.txt"
        
        with open(output_file, "w") as f:
            f.write(f"WHOOP Daily Plan - {today}\n")
            f.write("=" * 60 + "\n\n")
            f.write(plan)
        
        log.info(f"Plan saved to: {output_file}")
        
        if os.getenv("SEND_EMAIL", "true").lower() == "true":
            log.info("Sending email notification...")
            send_daily_plan_email(plan)
            log.info("Email sent successfully!")
        
        log.info("Daily plan generation completed successfully!")
        return True
        
    except Exception as e:
        log.error(f"Failed to generate daily plan: {e}")
        import traceback
        log.error(traceback.format_exc())
        return False


if __name__ == "__main__":
    success = run_daily_plan()
    exit(0 if success else 1)

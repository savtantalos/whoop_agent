"""
Connection test — verifies the full WHOOP auth flow and API reachability.

Run with:
    python tests/test_connection.py
"""

import os
import sys
import requests
from dotenv import load_dotenv

from whoop_agent.logger import log

load_dotenv()

WHOOP_BASE_URL = "https://api.prod.whoop.com/developer"


def check_env_vars():
    log.info("[1/3] Checking environment variables...")
    required = ["WHOOP_CLIENT_ID", "WHOOP_CLIENT_SECRET"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        log.error(f"Missing env vars: {', '.join(missing)}")
        log.info("Make sure your .env file has these values set.")
        sys.exit(1)
    log.info(f"WHOOP_CLIENT_ID  : {os.environ['WHOOP_CLIENT_ID'][:8]}...")
    log.info(f"WHOOP_CLIENT_SECRET: {'*' * 12}")
    log.info(f"WHOOP_REDIRECT_URI : {os.environ.get('WHOOP_REDIRECT_URI', 'http://localhost:8000/callback')}")


def get_token():
    log.info("[2/3] Running authentication flow...")
    from whoop_agent.auth import get_access_token
    token = get_access_token()
    log.info(f"Access token obtained: {token[:12]}...{token[-6:]}")
    return token


def verify_api_call(token: str):
    log.info("[3/3] Verifying token against WHOOP API...")
    resp = requests.get(
        f"{WHOOP_BASE_URL}/v1/user/profile/basic",
        headers={"Authorization": f"Bearer {token}"},
        timeout=15,
    )

    if resp.status_code == 200:
        data = resp.json()
        log.info("Connected successfully!")
        log.info(f"User ID    : {data.get('user_id')}")
        log.info(f"Name       : {data.get('first_name')} {data.get('last_name')}")
        log.info(f"Email      : {data.get('email')}")
    elif resp.status_code == 401:
        log.error("401 Unauthorized — token is invalid or expired.")
        log.info("Delete .whoop_tokens.json and re-run to force a new login.")
        sys.exit(1)
    else:
        log.error(f"Unexpected response: {resp.status_code} — {resp.text}")
        sys.exit(1)


if __name__ == "__main__":
    log.info("=" * 50)
    log.info("WHOOP Connection Test")
    log.info("=" * 50)

    check_env_vars()
    token = get_token()
    verify_api_call(token)

    log.info("All checks passed — WHOOP connection is working.")

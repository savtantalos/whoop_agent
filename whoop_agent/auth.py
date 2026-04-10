"""
WHOOP OAuth2 Authentication
============================
Flow:
  1. Build an authorization URL and open it in the browser.
  2. A tiny local HTTP server waits for WHOOP to redirect back with ?code=...
  3. Exchange the code for access_token + refresh_token via POST to WHOOP.
  4. Save tokens to .whoop_tokens.json so we don't re-authorize every run.
  5. On future runs: load the file, refresh if the token is expired.
"""

import json
import os
import secrets
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlencode, urlparse, parse_qs
from typing import Optional
import requests
from dotenv import load_dotenv

from whoop_agent.logger import log

load_dotenv()

# ── WHOOP OAuth2 endpoints ────────────────────────────────────────────────────
WHOOP_AUTH_URL  = "https://api.prod.whoop.com/oauth/oauth2/auth"
WHOOP_TOKEN_URL = "https://api.prod.whoop.com/oauth/oauth2/token"

# Data scopes we need: profile, all biometric reads, and offline (= refresh tokens)
WHOOP_SCOPES = (
    "read:profile "
    "read:body_measurement "
    "read:cycles "
    "read:recovery "
    "read:sleep "
    "read:workout "
    "offline"
)

# Where we persist the tokens between runs
TOKEN_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".whoop_tokens.json")


# ── Step 1: Local callback server ────────────────────────────────────────────

class _CallbackHandler(BaseHTTPRequestHandler):
    """
    Minimal HTTP handler that listens for GET /callback?code=...
    WHOOP redirects here after the user approves the app in the browser.
    """
    code: Optional[str] = None
    error: Optional[str] = None
    expected_state: Optional[str] = None

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        if "code" in params:
            returned_state = params.get("state", [None])[0]
            if _CallbackHandler.expected_state and returned_state != _CallbackHandler.expected_state:
                _CallbackHandler.error = "State mismatch — possible CSRF attack."
                self._respond("❌ State mismatch. Authorization rejected.")
                return
            _CallbackHandler.code = params["code"][0]
            self._respond("✅ Authorization successful! You can close this tab.")
        elif "error" in params:
            _CallbackHandler.error = params.get("error_description", params["error"])[0]
            self._respond(f"❌ Authorization failed: {_CallbackHandler.error}")
        else:
            self._respond("Unexpected callback — no code or error received.")

    def _respond(self, message: str):
        body = f"<html><body><h2 style='font-family:sans-serif'>{message}</h2></body></html>".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass  # suppress noisy access logs


def _run_callback_server(host: str, port: int, timeout: int = 120, state: Optional[str] = None) -> Optional[str]:
    """
    Start the local server and block until WHOOP redirects back (or timeout).
    Returns the authorization code string, or None on timeout.
    """
    _CallbackHandler.code = None
    _CallbackHandler.error = None
    _CallbackHandler.expected_state = state

    server = HTTPServer((host, port), _CallbackHandler)
    server.timeout = 1  # check for code every 1 second

    deadline = time.time() + timeout
    log.info(f"Waiting for WHOOP callback on http://{host}:{port}/callback  (timeout: {timeout}s)...")

    while time.time() < deadline:
        server.handle_request()
        if _CallbackHandler.code or _CallbackHandler.error:
            break

    server.server_close()

    if _CallbackHandler.error:
        raise RuntimeError(f"WHOOP authorization error: {_CallbackHandler.error}")

    return _CallbackHandler.code


# ── Step 2: Exchange code → tokens ───────────────────────────────────────────

def _exchange_code_for_tokens(code: str, redirect_uri: str) -> dict:
    """
    POST the authorization code to WHOOP and get back:
      - access_token  (valid ~1 hour)
      - refresh_token (valid ~30 days)
      - expires_in    (seconds until access_token expires)
    """
    resp = requests.post(
        WHOOP_TOKEN_URL,
        data={
            "grant_type":    "authorization_code",
            "code":          code,
            "redirect_uri":  redirect_uri,
            "client_id":     os.environ["WHOOP_CLIENT_ID"],
            "client_secret": os.environ["WHOOP_CLIENT_SECRET"],
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


# ── Step 3: Refresh an expired access token ──────────────────────────────────

def _refresh_access_token(refresh_token: str) -> dict:
    """
    Use the saved refresh_token to get a new access_token without user interaction.
    """
    resp = requests.post(
        WHOOP_TOKEN_URL,
        data={
            "grant_type":    "refresh_token",
            "refresh_token": refresh_token,
            "client_id":     os.environ["WHOOP_CLIENT_ID"],
            "client_secret": os.environ["WHOOP_CLIENT_SECRET"],
            "scope":         WHOOP_SCOPES,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


# ── Step 4: Token persistence ─────────────────────────────────────────────────

def _save_tokens(token_data: dict) -> None:
    """Save token response to disk, tagging it with the current timestamp."""
    token_data["saved_at"] = time.time()
    with open(TOKEN_FILE, "w") as f:
        json.dump(token_data, f, indent=2)
    log.info(f"Tokens saved to {TOKEN_FILE}")


def _load_tokens() -> Optional[dict]:
    """Load previously saved tokens, or return None if no token file exists."""
    if not os.path.exists(TOKEN_FILE):
        return None
    with open(TOKEN_FILE) as f:
        return json.load(f)


# ── Public API ────────────────────────────────────────────────────────────────

def get_access_token() -> str:
    """
    Return a valid WHOOP access token, handling all three scenarios:

      A) Token file exists + token is still valid   → return it directly
      B) Token file exists + token is expired       → refresh silently
      C) No token file                              → run the browser auth flow
    """
    tokens = _load_tokens()

    if tokens:
        saved_at   = tokens.get("saved_at", 0)
        expires_in = tokens.get("expires_in", 3600)

        # Scenario A: token is still valid (with 60s buffer before expiry)
        if time.time() < saved_at + expires_in - 60:
            log.info("Using cached WHOOP access token.")
            return tokens["access_token"]

        # Scenario B: token expired — try to refresh
        if tokens.get("refresh_token"):
            log.warning("Access token expired — refreshing...")
            new_tokens = _refresh_access_token(tokens["refresh_token"])
            _save_tokens(new_tokens)
            return new_tokens["access_token"]

    # Scenario C: no tokens at all — full browser flow
    return _run_browser_auth_flow()


def _run_browser_auth_flow() -> str:
    """
    Full OAuth2 Authorization Code flow:
      1. Build the WHOOP authorization URL.
      2. Open it in the user's default browser.
      3. Spin up a local server to capture the redirect.
      4. Exchange the code for tokens and persist them.
    """
    client_id    = os.environ["WHOOP_CLIENT_ID"]
    redirect_uri = os.environ.get("WHOOP_REDIRECT_URI", "http://localhost:8000/callback")

    # Parse redirect URI to know which host/port to bind the local server to
    parsed = urlparse(redirect_uri)
    host   = parsed.hostname or "localhost"
    port   = parsed.port or 8000

    # Build the URL the user visits to grant permission
    state = secrets.token_urlsafe(16)  # random 16-byte state, satisfies WHOOP's ≥8 char requirement
    params = {
        "client_id":     client_id,
        "redirect_uri":  redirect_uri,
        "response_type": "code",
        "scope":         WHOOP_SCOPES,
        "state":         state,
    }
    auth_url = f"{WHOOP_AUTH_URL}?{urlencode(params)}"

    log.info("Opening WHOOP authorization page in your browser...")
    log.info(f"If it doesn't open automatically, visit: {auth_url}")
    webbrowser.open(auth_url)

    # Wait for WHOOP to redirect back with the code
    code = _run_callback_server(host, port, state=state)
    if not code:
        raise RuntimeError("Timed out waiting for WHOOP authorization code.")

    log.info("Authorization code received. Exchanging for tokens...")
    token_data = _exchange_code_for_tokens(code, redirect_uri)
    _save_tokens(token_data)

    log.info("Authentication complete!")
    return token_data["access_token"]

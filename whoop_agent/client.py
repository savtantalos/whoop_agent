"""
WHOOP API client.

Usage:
    from whoop_agent.client import WhoopClient

    client = WhoopClient()
    snapshot = client.get_daily_snapshot()
    print(snapshot.recovery.recovery_score)
    print(snapshot.sleep.total_sleep_hours)
"""
from __future__ import annotations

from typing import List, Optional

import requests

from whoop_agent.auth import get_access_token
from whoop_agent.logger import log
from whoop_agent.models import (
    CycleData,
    DailySnapshot,
    RecoveryData,
    SleepData,
    UserProfile,
    WorkoutData,
)

_BASE = "https://api.prod.whoop.com/developer"


class WhoopClient:
    def __init__(self) -> None:
        token = get_access_token()
        self._session = requests.Session()
        self._session.headers.update({"Authorization": f"Bearer {token}"})

    def _get(self, path: str, **params) -> dict:
        resp = self._session.get(f"{_BASE}{path}", params=params, timeout=15)
        if resp.status_code == 401:
            token = get_access_token()
            self._session.headers.update({"Authorization": f"Bearer {token}"})
            resp = self._session.get(f"{_BASE}{path}", params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def close(self) -> None:
        self._session.close()

    def __enter__(self) -> "WhoopClient":
        return self

    def __exit__(self, *_) -> None:
        self.close()

    # ── Individual endpoints ──────────────────────────────────────────────────

    def get_profile(self) -> UserProfile:
        log.info("Fetching user profile...")
        data = self._get("/v1/user/profile/basic")
        return UserProfile.from_api(data)

    def get_latest_sleep(self) -> Optional[SleepData]:
        log.info("Fetching latest sleep...")
        data = self._get("/v2/activity/sleep", limit=1)
        records = data.get("records", [])
        if not records:
            log.warning("No sleep records found.")
            return None
        return SleepData.from_api(records[0])

    def get_latest_recovery(self) -> Optional[RecoveryData]:
        log.info("Fetching latest recovery...")
        data = self._get("/v2/recovery", limit=1)
        records = data.get("records", [])
        if not records:
            log.warning("No recovery records found.")
            return None
        return RecoveryData.from_api(records[0])

    def get_latest_cycle(self) -> Optional[CycleData]:
        log.info("Fetching latest cycle...")
        data = self._get("/v2/cycle", limit=1)
        records = data.get("records", [])
        if not records:
            log.warning("No cycle records found.")
            return None
        return CycleData.from_api(records[0])

    def get_recent_workouts(self, n: int = 5) -> List[WorkoutData]:
        log.info(f"Fetching last {n} workouts...")
        data = self._get("/v2/activity/workout", limit=n)
        return [WorkoutData.from_api(r) for r in data.get("records", [])]

    # ── Snapshot ──────────────────────────────────────────────────────────────

    def get_daily_snapshot(self) -> DailySnapshot:
        log.info("Building daily snapshot...")
        snapshot = DailySnapshot(
            profile=self.get_profile(),
            recovery=self.get_latest_recovery(),
            sleep=self.get_latest_sleep(),
            cycle=self.get_latest_cycle(),
            workouts=self.get_recent_workouts(),
        )
        log.info(
            f"Snapshot ready — recovery={snapshot.recovery.recovery_score if snapshot.recovery else 'N/A'}, "
            f"sleep={snapshot.sleep.total_sleep_hours if snapshot.sleep else 'N/A'}h, "
            f"strain={snapshot.cycle.strain if snapshot.cycle else 'N/A'}, "
            f"workouts={len(snapshot.workouts)}"
        )
        return snapshot

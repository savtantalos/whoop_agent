"""
Snapshot test — fetches a real DailySnapshot from WHOOP and prints every field.

Run with:
    .venv/bin/python tests/test_snapshot.py
"""

import pytest
from dotenv import load_dotenv

load_dotenv()

from whoop_agent.client import WhoopClient
from whoop_agent.logger import log


@pytest.mark.integration
def test_snapshot() -> None:
    client = WhoopClient()
    snap = client.get_daily_snapshot()

    log.info("━━━━━━━━━━━━━━━━  DAILY SNAPSHOT  ━━━━━━━━━━━━━━━━")

    # ── Profile ───────────────────────────────────────────────────────────────
    log.info(f"[Profile]  {snap.profile.full_name}  |  {snap.profile.email}")

    # ── Recovery ──────────────────────────────────────────────────────────────
    if snap.recovery:
        r = snap.recovery
        log.info(
            f"[Recovery] score={r.recovery_score}  "
            f"hrv={r.hrv_rmssd} ms  "
            f"rhr={r.resting_heart_rate} bpm  "
            f"spo2={r.spo2_pct}%  "
            f"skin_temp={r.skin_temp_celsius}°C  "
            f"state={r.score_state}"
        )
    else:
        log.warning("[Recovery] No recovery data available.")

    # ── Sleep ─────────────────────────────────────────────────────────────────
    if snap.sleep:
        s = snap.sleep
        log.info(
            f"[Sleep]    total={s.total_sleep_hours}h  "
            f"performance={s.performance_pct}%  "
            f"efficiency={s.efficiency_pct}%  "
            f"consistency={s.consistency_pct}%  "
            f"resp_rate={s.respiratory_rate}  "
            f"nap={s.nap}  state={s.score_state}"
        )
        if s.stages:
            st = s.stages
            log.info(
                f"[Stages]   light={round(st.light_sleep_milli/3_600_000, 2)}h  "
                f"sws={round(st.slow_wave_milli/3_600_000, 2)}h  "
                f"rem={round(st.rem_milli/3_600_000, 2)}h  "
                f"awake={round(st.awake_milli/3_600_000, 2)}h  "
                f"cycles={st.cycle_count}  disturbances={st.disturbance_count}"
            )
    else:
        log.warning("[Sleep]    No sleep data available.")

    # ── Cycle ─────────────────────────────────────────────────────────────────
    if snap.cycle:
        c = snap.cycle
        log.info(
            f"[Cycle]    strain={c.strain}  "
            f"kj={c.kilojoule}  "
            f"avg_hr={c.avg_heart_rate} bpm  "
            f"max_hr={c.max_heart_rate} bpm  "
            f"state={c.score_state}"
        )
    else:
        log.warning("[Cycle]    No cycle data available.")

    # ── Workouts ──────────────────────────────────────────────────────────────
    if snap.workouts:
        log.info(f"[Workouts] {len(snap.workouts)} recent workout(s):")
        for i, w in enumerate(snap.workouts, 1):
            log.info(
                f"  #{i}  {w.sport_name} (id={w.sport_id})  "
                f"strain={w.strain}  "
                f"avg_hr={w.avg_heart_rate} bpm  "
                f"max_hr={w.max_heart_rate} bpm  "
                f"kj={w.kilojoule}  "
                f"recorded={round(w.percent_recorded, 1) if w.percent_recorded is not None else 'N/A'}%  "
                f"dist={w.distance_meter}m  "
                f"start={w.start}"
            )
            if w.zone_durations:
                z = w.zone_durations
                log.info(
                    f"       zones(ms)  z0={z.zone_zero_milli}  z1={z.zone_one_milli}  "
                    f"z2={z.zone_two_milli}  z3={z.zone_three_milli}  "
                    f"z4={z.zone_four_milli}  z5={z.zone_five_milli}"
                )
    else:
        log.info("[Workouts] No recent workouts found.")

    log.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")


if __name__ == "__main__":
    test_snapshot()

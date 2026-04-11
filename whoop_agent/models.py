"""
Data models for WHOOP API responses.

All models are frozen dataclasses built from raw API dicts via from_api()
classmethods, giving clean dot-notation access to every field.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional


# ── User ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class UserProfile:
    user_id: int
    email: str
    first_name: str
    last_name: str

    @classmethod
    def from_api(cls, d: dict) -> "UserProfile":
        return cls(
            user_id=d["user_id"],
            email=d.get("email", ""),
            first_name=d.get("first_name", ""),
            last_name=d.get("last_name", ""),
        )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


# ── Sleep ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class SleepStages:
    total_in_bed_milli: int
    total_sleep_milli: int
    light_sleep_milli: int
    slow_wave_milli: int
    rem_milli: int
    awake_milli: int
    cycle_count: int
    disturbance_count: int

    @classmethod
    def from_api(cls, d: dict) -> "SleepStages":
        return cls(
            total_in_bed_milli=d.get("total_in_bed_time_milli", 0),
            total_sleep_milli=(
                d.get("total_light_sleep_time_milli", 0)
                + d.get("total_slow_wave_sleep_time_milli", 0)
                + d.get("total_rem_sleep_time_milli", 0)
            ),
            light_sleep_milli=d.get("total_light_sleep_time_milli", 0),
            slow_wave_milli=d.get("total_slow_wave_sleep_time_milli", 0),
            rem_milli=d.get("total_rem_sleep_time_milli", 0),
            awake_milli=d.get("total_awake_time_milli", 0),
            cycle_count=d.get("sleep_cycle_count", 0),
            disturbance_count=d.get("disturbance_count", 0),
        )


@dataclass(frozen=True)
class SleepData:
    id: str
    start: str
    end: str
    nap: bool
    score_state: str
    performance_pct: Optional[float]
    efficiency_pct: Optional[float]
    consistency_pct: Optional[float]
    respiratory_rate: Optional[float]
    stages: Optional[SleepStages]

    @classmethod
    def from_api(cls, d: dict) -> "SleepData":
        score = d.get("score") or {}
        stage_summary = score.get("stage_summary") or {}
        return cls(
            id=d["id"],
            start=d.get("start", ""),
            end=d.get("end", ""),
            nap=d.get("nap", False),
            score_state=d.get("score_state", "UNKNOWN"),
            performance_pct=score.get("sleep_performance_percentage"),
            efficiency_pct=score.get("sleep_efficiency_percentage"),
            consistency_pct=score.get("sleep_consistency_percentage"),
            respiratory_rate=score.get("respiratory_rate"),
            stages=SleepStages.from_api(stage_summary) if stage_summary else None,
        )

    @property
    def total_sleep_hours(self) -> Optional[float]:
        if self.stages:
            return round(self.stages.total_sleep_milli / 3_600_000, 2)
        return None


# ── Recovery ──────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RecoveryData:
    cycle_id: int
    sleep_id: str
    score_state: str
    recovery_score: Optional[float]
    resting_heart_rate: Optional[float]
    hrv_rmssd: Optional[float]
    spo2_pct: Optional[float]
    skin_temp_celsius: Optional[float]

    @classmethod
    def from_api(cls, d: dict) -> "RecoveryData":
        score = d.get("score") or {}
        return cls(
            cycle_id=d.get("cycle_id", 0),
            sleep_id=d.get("sleep_id", ""),
            score_state=d.get("score_state", "UNKNOWN"),
            recovery_score=score.get("recovery_score"),
            resting_heart_rate=score.get("resting_heart_rate"),
            hrv_rmssd=score.get("hrv_rmssd_milli"),
            spo2_pct=score.get("spo2_percentage"),
            skin_temp_celsius=score.get("skin_temp_celsius"),
        )


# ── Cycle ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CycleData:
    id: int
    start: str
    end: Optional[str]
    score_state: str
    strain: Optional[float]
    kilojoule: Optional[float]
    avg_heart_rate: Optional[int]
    max_heart_rate: Optional[int]

    @classmethod
    def from_api(cls, d: dict) -> "CycleData":
        score = d.get("score") or {}
        return cls(
            id=d["id"],
            start=d.get("start", ""),
            end=d.get("end"),
            score_state=d.get("score_state", "UNKNOWN"),
            strain=score.get("strain"),
            kilojoule=score.get("kilojoule"),
            avg_heart_rate=score.get("average_heart_rate"),
            max_heart_rate=score.get("max_heart_rate"),
        )


# ── Workout ───────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ZoneDurations:
    """Time spent in each heart rate zone during a workout, all values in milliseconds."""

    zone_zero_milli: int
    zone_one_milli: int
    zone_two_milli: int
    zone_three_milli: int
    zone_four_milli: int
    zone_five_milli: int

    @classmethod
    def from_api(cls, d: dict) -> "ZoneDurations":
        """Parse the zone_durations block from a WHOOP workout score dict."""
        return cls(
            zone_zero_milli=d.get("zone_zero_milli", 0),
            zone_one_milli=d.get("zone_one_milli", 0),
            zone_two_milli=d.get("zone_two_milli", 0),
            zone_three_milli=d.get("zone_three_milli", 0),
            zone_four_milli=d.get("zone_four_milli", 0),
            zone_five_milli=d.get("zone_five_milli", 0),
        )

    @property
    def zone_zero_seconds(self) -> int:
        return self.zone_zero_milli // 1000

    @property
    def zone_one_seconds(self) -> int:
        return self.zone_one_milli // 1000

    @property
    def zone_two_seconds(self) -> int:
        return self.zone_two_milli // 1000

    @property
    def zone_three_seconds(self) -> int:
        return self.zone_three_milli // 1000

    @property
    def zone_four_seconds(self) -> int:
        return self.zone_four_milli // 1000

    @property
    def zone_five_seconds(self) -> int:
        return self.zone_five_milli // 1000


@dataclass(frozen=True)
class WorkoutData:
    id: str
    sport_id: int
    sport_name: str
    start: str
    end: str
    score_state: str
    strain: Optional[float]
    avg_heart_rate: Optional[int]
    max_heart_rate: Optional[int]
    kilojoule: Optional[float]
    percent_recorded: Optional[float]
    distance_meter: Optional[float]
    altitude_gain_meter: Optional[float]
    altitude_change_meter: Optional[float]
    zone_durations: Optional[ZoneDurations]

    @classmethod
    def from_api(cls, d: dict) -> "WorkoutData":
        score = d.get("score") or {}
        zone_data = score.get("zone_durations")
        return cls(
            id=d["id"],
            sport_id=d.get("sport_id", -1),
            sport_name=d.get("sport_name", ""),
            start=d.get("start", ""),
            end=d.get("end", ""),
            score_state=d.get("score_state", "UNKNOWN"),
            strain=score.get("strain"),
            avg_heart_rate=score.get("average_heart_rate"),
            max_heart_rate=score.get("max_heart_rate"),
            kilojoule=score.get("kilojoule"),
            percent_recorded=score.get("percent_recorded"),
            distance_meter=score.get("distance_meter"),
            altitude_gain_meter=score.get("altitude_gain_meter"),
            altitude_change_meter=score.get("altitude_change_meter"),
            zone_durations=ZoneDurations.from_api(zone_data) if zone_data else None,
        )


# ── Daily Snapshot ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class DailySnapshot:
    profile: UserProfile
    recovery: Optional[RecoveryData]
    sleep: Optional[SleepData]
    cycle: Optional[CycleData]
    workouts: List[WorkoutData]

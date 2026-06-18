import os
from datetime import datetime
from typing import Optional, List, Dict, Any
from supabase import create_client, Client
from whoop_agent.logger import log


class SupabaseClient:
    def __init__(self):
        supabase_url = os.getenv("SUPABASE_URL")
        supabase_key = os.getenv("SUPABASE_KEY")
        
        if not supabase_url or not supabase_key:
            raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment")
        
        self.client: Client = create_client(supabase_url, supabase_key)
        log.info("Supabase client initialized")
    
    def save_snapshot(self, date: str, snapshot_data: Dict[str, Any]) -> Dict[str, Any]:
        try:
            data = {
                "date": date,
                "profile_name": snapshot_data.get("profile_name"),
                "profile_email": snapshot_data.get("profile_email"),
                "recovery_score": snapshot_data.get("recovery", {}).get("recovery_score"),
                "hrv_rmssd": snapshot_data.get("recovery", {}).get("hrv_rmssd"),
                "resting_heart_rate": snapshot_data.get("recovery", {}).get("resting_heart_rate"),
                "spo2_pct": snapshot_data.get("recovery", {}).get("spo2_pct"),
                "skin_temp_celsius": snapshot_data.get("recovery", {}).get("skin_temp_celsius"),
                "sleep_hours": snapshot_data.get("sleep", {}).get("total_sleep_hours"),
                "sleep_performance": snapshot_data.get("sleep", {}).get("performance_pct"),
                "sleep_efficiency": snapshot_data.get("sleep", {}).get("efficiency_pct"),
                "strain": snapshot_data.get("cycle", {}).get("strain"),
                "kilojoule": snapshot_data.get("cycle", {}).get("kilojoule"),
                "avg_heart_rate": snapshot_data.get("cycle", {}).get("avg_heart_rate"),
                "max_heart_rate": snapshot_data.get("cycle", {}).get("max_heart_rate"),
                "workouts_count": len(snapshot_data.get("workouts", [])),
                "raw_data": snapshot_data,
                "created_at": datetime.utcnow().isoformat(),
            }
            
            result = self.client.table("snapshots").upsert(data, on_conflict="date").execute()
            log.info(f"Snapshot saved to Supabase for {date}")
            return result.data[0] if result.data else {}
            
        except Exception as e:
            log.error(f"Failed to save snapshot to Supabase: {e}")
            raise
    
    def save_plan(self, date: str, plan_text: str, snapshot_data: Any) -> Dict[str, Any]:
        try:
            snapshot_dict = self._snapshot_to_dict(snapshot_data)
            snapshot_record = self.save_snapshot(date, snapshot_dict)
            
            data = {
                "date": date,
                "plan_text": plan_text,
                "snapshot_id": snapshot_record.get("id"),
                "created_at": datetime.utcnow().isoformat(),
            }
            
            result = self.client.table("daily_plans").upsert(data, on_conflict="date").execute()
            log.info(f"Plan saved to Supabase for {date}")
            return result.data[0] if result.data else {}
            
        except Exception as e:
            log.error(f"Failed to save plan to Supabase: {e}")
            raise
    
    def get_plan(self, date: str) -> Optional[Dict[str, Any]]:
        try:
            result = self.client.table("daily_plans").select("*").eq("date", date).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            log.error(f"Failed to get plan from Supabase: {e}")
            return None
    
    def get_recent_plans(self, days: int = 7) -> List[Dict[str, Any]]:
        try:
            result = (
                self.client.table("snapshots")
                .select("*")
                .order("date", desc=True)
                .limit(days)
                .execute()
            )
            return result.data if result.data else []
        except Exception as e:
            log.error(f"Failed to get recent plans from Supabase: {e}")
            return []
    
    def get_snapshot(self, date: str) -> Optional[Dict[str, Any]]:
        try:
            result = self.client.table("snapshots").select("*").eq("date", date).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            log.error(f"Failed to get snapshot from Supabase: {e}")
            return None
    
    def get_stats_summary(self, days: int = 7) -> Dict[str, Any]:
        try:
            snapshots = self.get_recent_plans(days=days)
            
            if not snapshots:
                return {"message": "No data available"}
            
            recovery_scores = [s["recovery_score"] for s in snapshots if s.get("recovery_score")]
            sleep_hours = [s["sleep_hours"] for s in snapshots if s.get("sleep_hours")]
            strain_values = [s["strain"] for s in snapshots if s.get("strain")]
            
            return {
                "period_days": days,
                "data_points": len(snapshots),
                "recovery": {
                    "average": round(sum(recovery_scores) / len(recovery_scores), 1) if recovery_scores else None,
                    "min": min(recovery_scores) if recovery_scores else None,
                    "max": max(recovery_scores) if recovery_scores else None,
                },
                "sleep": {
                    "average_hours": round(sum(sleep_hours) / len(sleep_hours), 2) if sleep_hours else None,
                    "min_hours": round(min(sleep_hours), 2) if sleep_hours else None,
                    "max_hours": round(max(sleep_hours), 2) if sleep_hours else None,
                },
                "strain": {
                    "average": round(sum(strain_values) / len(strain_values), 2) if strain_values else None,
                    "min": round(min(strain_values), 2) if strain_values else None,
                    "max": round(max(strain_values), 2) if strain_values else None,
                },
            }
        except Exception as e:
            log.error(f"Failed to get stats summary: {e}")
            return {"error": str(e)}
    
    def _snapshot_to_dict(self, snapshot) -> Dict[str, Any]:
        result = {
            "date": datetime.now().strftime("%Y-%m-%d"),
            "profile_name": snapshot.profile.full_name if snapshot.profile else None,
            "profile_email": snapshot.profile.email if snapshot.profile else None,
        }
        
        if snapshot.recovery:
            r = snapshot.recovery
            result["recovery"] = {
                "recovery_score": r.recovery_score,
                "hrv_rmssd": r.hrv_rmssd,
                "resting_heart_rate": r.resting_heart_rate,
                "spo2_pct": r.spo2_pct,
                "skin_temp_celsius": r.skin_temp_celsius,
                "score_state": r.score_state,
            }
        
        if snapshot.sleep:
            s = snapshot.sleep
            result["sleep"] = {
                "total_sleep_hours": s.total_sleep_hours,
                "performance_pct": s.performance_pct,
                "efficiency_pct": s.efficiency_pct,
                "consistency_pct": s.consistency_pct,
                "respiratory_rate": s.respiratory_rate,
                "nap": s.nap,
                "score_state": s.score_state,
            }
        
        if snapshot.cycle:
            c = snapshot.cycle
            result["cycle"] = {
                "strain": c.strain,
                "kilojoule": c.kilojoule,
                "avg_heart_rate": c.avg_heart_rate,
                "max_heart_rate": c.max_heart_rate,
                "score_state": c.score_state,
            }
        
        if snapshot.workouts:
            result["workouts"] = [
                {
                    "sport_name": w.sport_name,
                    "sport_id": w.sport_id,
                    "strain": w.strain,
                    "avg_heart_rate": w.avg_heart_rate,
                    "max_heart_rate": w.max_heart_rate,
                    "kilojoule": w.kilojoule,
                    "start": w.start,
                }
                for w in snapshot.workouts
            ]
        
        return result

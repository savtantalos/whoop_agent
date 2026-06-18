"""
LangGraph agent for generating daily training and diet plans.

Uses Claude with tool calls to query WHOOP biometric data and produce
a personalized plan based on recovery, sleep, strain, and workout history.
"""
from __future__ import annotations

import os
from typing import Annotated, Literal, TypedDict

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode

from whoop_agent.client import WhoopClient
from whoop_agent.logger import log
from whoop_agent.models import DailySnapshot


class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


class WhoopAgent:
    """
    LangGraph agent that generates personalized training and diet plans.
    
    The agent uses Claude with tool calls to query WHOOP biometric data
    (recovery, sleep, cycle, workouts) and then generates a detailed plan.
    """

    def __init__(self, snapshot: DailySnapshot) -> None:
        self.snapshot = snapshot
        
        # Build tools as closures over the snapshot
        self.tools = [
            self._make_get_profile_tool(),
            self._make_get_recovery_tool(),
            self._make_get_sleep_tool(),
            self._make_get_cycle_tool(),
            self._make_get_workouts_tool(),
        ]
        
        # Initialize Claude with tools
        api_key_claude = os.getenv("ANTHROPIC_API_KEY")
        if not api_key_claude:
            raise ValueError("ANTHROPIC_API_KEY not found in environment")
        
        self.llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            api_key=api_key_claude,
            temperature=0.7,
        ).bind_tools(self.tools)
        
        # Build the graph
        self.graph = self._build_graph()

    def _make_get_profile_tool(self):
        snapshot = self.snapshot
        
        @tool
        def get_profile() -> str:
            """Get user profile information (name, email)."""
            p = snapshot.profile
            return f"Name: {p.full_name}, Email: {p.email}"
        
        return get_profile

    def _make_get_recovery_tool(self):
        snapshot = self.snapshot
        
        @tool
        def get_recovery() -> str:
            """Get today's recovery score and physiological metrics (HRV, RHR, SpO2, skin temp)."""
            r = snapshot.recovery
            if not r:
                return "No recovery data available."
            
            return (
                f"Recovery Score: {r.recovery_score}/100\n"
                f"HRV (RMSSD): {r.hrv_rmssd} ms\n"
                f"Resting Heart Rate: {r.resting_heart_rate} bpm\n"
                f"SpO2: {r.spo2_pct}%\n"
                f"Skin Temperature: {r.skin_temp_celsius}°C\n"
                f"State: {r.score_state}"
            )
        
        return get_recovery

    def _make_get_sleep_tool(self):
        snapshot = self.snapshot
        
        @tool
        def get_sleep() -> str:
            """Get last night's sleep data (duration, quality, stages, efficiency)."""
            s = snapshot.sleep
            if not s:
                return "No sleep data available."
            
            result = (
                f"Total Sleep: {s.total_sleep_hours}h\n"
                f"Performance: {s.performance_pct}%\n"
                f"Efficiency: {s.efficiency_pct}%\n"
                f"Consistency: {s.consistency_pct}%\n"
                f"Respiratory Rate: {s.respiratory_rate} breaths/min\n"
                f"Nap: {s.nap}\n"
                f"State: {s.score_state}"
            )
            
            if s.stages:
                st = s.stages
                result += (
                    f"\n\nSleep Stages:\n"
                    f"  Light: {round(st.light_sleep_milli/3_600_000, 2)}h\n"
                    f"  SWS: {round(st.slow_wave_milli/3_600_000, 2)}h\n"
                    f"  REM: {round(st.rem_milli/3_600_000, 2)}h\n"
                    f"  Awake: {round(st.awake_milli/3_600_000, 2)}h\n"
                    f"  Cycles: {st.cycle_count}\n"
                    f"  Disturbances: {st.disturbance_count}"
                )
            
            return result
        
        return get_sleep

    def _make_get_cycle_tool(self):
        snapshot = self.snapshot
        
        @tool
        def get_cycle() -> str:
            """Get today's physiological cycle (strain, energy expenditure, heart rate)."""
            c = snapshot.cycle
            if not c:
                return "No cycle data available."
            
            return (
                f"Strain: {c.strain}/21\n"
                f"Energy: {c.kilojoule} kJ\n"
                f"Average HR: {c.avg_heart_rate} bpm\n"
                f"Max HR: {c.max_heart_rate} bpm\n"
                f"State: {c.score_state}"
            )
        
        return get_cycle

    def _make_get_workouts_tool(self):
        snapshot = self.snapshot
        
        @tool
        def get_recent_workouts() -> str:
            """Get the last 5 workouts (sport, strain, heart rate, zones)."""
            workouts = snapshot.workouts
            if not workouts:
                return "No recent workouts found."
            
            result = f"Found {len(workouts)} recent workout(s):\n\n"
            for i, w in enumerate(workouts, 1):
                result += (
                    f"#{i} {w.sport_name} (ID: {w.sport_id})\n"
                    f"  Start: {w.start}\n"
                    f"  Strain: {w.strain}/21\n"
                    f"  Avg HR: {w.avg_heart_rate} bpm\n"
                    f"  Max HR: {w.max_heart_rate} bpm\n"
                    f"  Energy: {w.kilojoule} kJ\n"
                    f"  Recorded: {round(w.percent_recorded, 1) if w.percent_recorded is not None else 'N/A'}%\n"
                )
                
                if w.zone_durations:
                    z = w.zone_durations
                    result += (
                        f"  Zones (seconds): "
                        f"Z0={z.zone_zero_seconds} Z1={z.zone_one_seconds} "
                        f"Z2={z.zone_two_seconds} Z3={z.zone_three_seconds} "
                        f"Z4={z.zone_four_seconds} Z5={z.zone_five_seconds}\n"
                    )
                
                result += "\n"
            
            return result.strip()
        
        return get_recent_workouts

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("agent", self._agent_node)
        workflow.add_node("tools", ToolNode(self.tools))
        
        # Add edges
        workflow.set_entry_point("agent")
        workflow.add_conditional_edges(
            "agent",
            self._should_continue,
            {
                "continue": "tools",
                "end": END,
            }
        )
        workflow.add_edge("tools", "agent")
        
        return workflow.compile()

    def _agent_node(self, state: AgentState) -> dict:
        """Agent node: calls Claude with the current messages."""
        log.debug(f"Agent node called with {len(state['messages'])} message(s)")
        response = self.llm.invoke(state["messages"])
        return {"messages": [response]}

    def _should_continue(self, state: AgentState) -> Literal["continue", "end"]:
        """Decide whether to continue to tools or end."""
        last_message = state["messages"][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            log.debug(f"Agent requested {len(last_message.tool_calls)} tool call(s)")
            return "continue"
        log.debug("Agent finished, no more tool calls")
        return "end"

    def run(self, user_request: str | None = None) -> str:
        """
        Run the agent to generate a daily plan.
        
        Args:
            user_request: Optional custom request. If None, uses default prompt.
        
        Returns:
            The generated training and diet plan as a string.
        """
        if user_request is None:
            user_request = (
                "You are a professional fitness and nutrition coach. "
                "Based on my WHOOP biometric data, generate a detailed daily plan with:\n\n"
                "1. **Training Recommendations**: What type of workout should I do today? "
                "Should I focus on recovery, moderate activity, or high intensity? "
                "Consider my recovery score, sleep quality, and recent strain.\n\n"
                "2. **Diet Recommendations**: What should I eat today to support my training "
                "and recovery? Include macronutrient targets (protein, carbs, fats), "
                "hydration goals, and meal timing suggestions.\n\n"
                "Use the available tools to query my data, then provide a comprehensive plan. "
                "Be specific and actionable."
            )
        
        log.info("Starting agent run...")
        log.debug(f"User request: {user_request[:100]}...")
        
        initial_state = {
            "messages": [HumanMessage(content=user_request)]
        }
        
        result = self.graph.invoke(initial_state)
        final_message = result["messages"][-1]
        
        log.info("Agent run complete")
        return final_message.content


def generate_daily_plan(snapshot: DailySnapshot, custom_request: str | None = None) -> str:
    """
    Convenience function to generate a daily plan from a snapshot.
    
    Args:
        snapshot: DailySnapshot with all WHOOP biometric data
        custom_request: Optional custom prompt for the agent
    
    Returns:
        The generated plan as a string
    """
    agent = WhoopAgent(snapshot)
    return agent.run(custom_request)

import chainlit as cl
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

from whoop_agent.client import WhoopClient
from whoop_agent.agent import WhoopAgent
from whoop_agent.logger import log
from integrations.supabase_client import SupabaseClient


supabase_client = SupabaseClient()


@cl.on_chat_start
async def start():
    await cl.Message(
        content="👋 **Welcome to WHOOP Agent!**\n\nI'm your AI-powered training and nutrition coach. I analyze your WHOOP biometric data to provide personalized recommendations.\n\n**What I can do:**\n- 📊 Generate daily training and diet plans\n- 💬 Answer questions about your recovery, sleep, and strain\n- 🍽️ Discuss meal planning and nutrition\n- 📈 Show your recent trends and metrics\n\n**Try asking:**\n- \"Generate my daily plan\"\n- \"What was my recovery score today?\"\n- \"Should I train hard today?\"\n- \"What should I eat for breakfast?\"\n- \"Show my sleep trends\""
    ).send()
    
    try:
        client = WhoopClient()
        snapshot = client.get_daily_snapshot()
        
        cl.user_session.set("snapshot", snapshot)
        cl.user_session.set("whoop_client", client)
        
        recovery_emoji = "🟢" if snapshot.recovery and snapshot.recovery.recovery_score >= 67 else "🟡" if snapshot.recovery and snapshot.recovery.recovery_score >= 34 else "🔴"
        
        status_msg = f"""
**Today's Status** {recovery_emoji}

📅 **Date**: {datetime.now().strftime('%B %d, %Y')}
"""
        
        if snapshot.recovery:
            status_msg += f"💚 **Recovery**: {snapshot.recovery.recovery_score}%\n"
            status_msg += f"❤️ **RHR**: {snapshot.recovery.resting_heart_rate} bpm\n"
            status_msg += f"📊 **HRV**: {snapshot.recovery.hrv_rmssd} ms\n"
        
        if snapshot.sleep:
            status_msg += f"😴 **Sleep**: {snapshot.sleep.total_sleep_hours}h\n"
        
        if snapshot.cycle:
            status_msg += f"⚡ **Strain**: {snapshot.cycle.strain}/21\n"
        
        await cl.Message(content=status_msg).send()
        
    except Exception as e:
        log.error(f"Failed to fetch WHOOP data: {e}")
        await cl.Message(
            content="⚠️ Could not fetch WHOOP data. You can still chat with me, but I won't have access to your latest metrics."
        ).send()


@cl.on_message
async def main(message: cl.Message):
    user_message = message.content.lower()
    
    if "generate" in user_message and "plan" in user_message:
        await generate_daily_plan()
    
    elif "recovery" in user_message or "score" in user_message:
        await show_recovery()
    
    elif "sleep" in user_message:
        await show_sleep()
    
    elif "strain" in user_message or "workout" in user_message:
        await show_strain()
    
    elif "history" in user_message or "trend" in user_message:
        await show_history()
    
    else:
        await chat_with_ai(message.content)


async def generate_daily_plan():
    msg = cl.Message(content="")
    await msg.send()
    
    try:
        snapshot = cl.user_session.get("snapshot")
        
        if not snapshot:
            await msg.stream_token("⚠️ No WHOOP data available. Please restart the chat.")
            await msg.update()
            return
        
        await msg.stream_token("🤖 Analyzing your WHOOP data...\n\n")
        
        agent = WhoopAgent(snapshot)
        
        await msg.stream_token("📊 Generating personalized plan...\n\n")
        
        plan = agent.run()
        
        await msg.stream_token("---\n\n")
        await msg.stream_token(plan)
        await msg.update()
        
        today = datetime.now().strftime("%Y-%m-%d")
        supabase_client.save_plan(
            date=today,
            plan_text=plan,
            snapshot_data=snapshot
        )
        
        await cl.Message(
            content="✅ Plan saved to database and ready to view anytime!"
        ).send()
        
    except Exception as e:
        log.error(f"Failed to generate plan: {e}")
        await msg.stream_token(f"\n\n❌ Error: {str(e)}")
        await msg.update()


async def show_recovery():
    snapshot = cl.user_session.get("snapshot")
    
    if not snapshot or not snapshot.recovery:
        await cl.Message(content="⚠️ No recovery data available.").send()
        return
    
    r = snapshot.recovery
    
    score_emoji = "🟢" if r.recovery_score >= 67 else "🟡" if r.recovery_score >= 34 else "🔴"
    
    content = f"""
## {score_emoji} Recovery Score: {r.recovery_score}%

**Physiological Metrics:**
- ❤️ **Resting Heart Rate**: {r.resting_heart_rate} bpm
- 📊 **HRV (RMSSD)**: {r.hrv_rmssd} ms
- 🫁 **SpO2**: {r.spo2_pct}%
- 🌡️ **Skin Temperature**: {r.skin_temp_celsius}°C

**Status**: {r.score_state}

**What this means:**
"""
    
    if r.recovery_score >= 67:
        content += "✅ You're well recovered! Good day for high-intensity training."
    elif r.recovery_score >= 34:
        content += "⚠️ Moderate recovery. Consider moderate intensity or active recovery."
    else:
        content += "🚨 Low recovery. Prioritize rest and recovery today."
    
    await cl.Message(content=content).send()


async def show_sleep():
    snapshot = cl.user_session.get("snapshot")
    
    if not snapshot or not snapshot.sleep:
        await cl.Message(content="⚠️ No sleep data available.").send()
        return
    
    s = snapshot.sleep
    
    content = f"""
## 😴 Sleep Summary

**Overall:**
- ⏰ **Total Sleep**: {s.total_sleep_hours}h
- 📈 **Performance**: {s.performance_pct}%
- ⚡ **Efficiency**: {s.efficiency_pct}%
- 🔄 **Consistency**: {s.consistency_pct}%
- 🫁 **Respiratory Rate**: {s.respiratory_rate} breaths/min

**Status**: {s.score_state}
"""
    
    if s.stages:
        st = s.stages
        content += f"""
**Sleep Stages:**
- 🌙 **Light Sleep**: {round(st.light_sleep_milli/3_600_000, 2)}h
- 💤 **Deep Sleep (SWS)**: {round(st.slow_wave_milli/3_600_000, 2)}h
- 🌈 **REM Sleep**: {round(st.rem_milli/3_600_000, 2)}h
- 👁️ **Awake**: {round(st.awake_milli/3_600_000, 2)}h
- 🔄 **Sleep Cycles**: {st.cycle_count}
- ⚠️ **Disturbances**: {st.disturbance_count}
"""
    
    await cl.Message(content=content).send()


async def show_strain():
    snapshot = cl.user_session.get("snapshot")
    
    if not snapshot or not snapshot.cycle:
        await cl.Message(content="⚠️ No strain data available.").send()
        return
    
    c = snapshot.cycle
    
    content = f"""
## ⚡ Today's Strain

**Current Metrics:**
- 📊 **Strain**: {c.strain}/21
- 🔥 **Energy Burned**: {c.kilojoule} kJ
- ❤️ **Average HR**: {c.avg_heart_rate} bpm
- 🔝 **Max HR**: {c.max_heart_rate} bpm

**Status**: {c.score_state}
"""
    
    if snapshot.workouts:
        content += f"\n**Recent Workouts**: {len(snapshot.workouts)} workout(s)\n\n"
        for i, w in enumerate(snapshot.workouts[:3], 1):
            content += f"{i}. **{w.sport_name}** - Strain: {w.strain}, Avg HR: {w.avg_heart_rate} bpm\n"
    
    await cl.Message(content=content).send()


async def show_history():
    msg = cl.Message(content="📊 Fetching your history...\n\n")
    await msg.send()
    
    try:
        history = supabase_client.get_recent_plans(days=7)
        
        if not history:
            await msg.stream_token("No historical data found.")
            await msg.update()
            return
        
        await msg.stream_token(f"**Last {len(history)} Days:**\n\n")
        
        for entry in history:
            date = entry.get('date', 'Unknown')
            recovery = entry.get('recovery_score', 'N/A')
            sleep = entry.get('sleep_hours', 'N/A')
            strain = entry.get('strain', 'N/A')
            
            await msg.stream_token(
                f"📅 **{date}** - Recovery: {recovery}%, Sleep: {sleep}h, Strain: {strain}\n"
            )
        
        await msg.update()
        
    except Exception as e:
        log.error(f"Failed to fetch history: {e}")
        await msg.stream_token(f"\n\n❌ Error: {str(e)}")
        await msg.update()


async def chat_with_ai(user_message: str):
    msg = cl.Message(content="")
    await msg.send()
    
    try:
        snapshot = cl.user_session.get("snapshot")
        
        from langchain_anthropic import ChatAnthropic
        from langchain_core.messages import HumanMessage, SystemMessage
        
        llm = ChatAnthropic(
            model="claude-sonnet-4-20250514",
            api_key=os.getenv("ANTHROPIC_API_KEY"),
            temperature=0.7,
            streaming=True,
        )
        
        context = ""
        if snapshot:
            if snapshot.recovery:
                context += f"Recovery: {snapshot.recovery.recovery_score}%, "
            if snapshot.sleep:
                context += f"Sleep: {snapshot.sleep.total_sleep_hours}h, "
            if snapshot.cycle:
                context += f"Strain: {snapshot.cycle.strain}/21"
        
        system_prompt = f"""You are a professional fitness and nutrition coach AI assistant.
You have access to the user's WHOOP biometric data.

Current status: {context}

Provide helpful, personalized advice on training, recovery, nutrition, and meal planning.
Be conversational and supportive."""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_message)
        ]
        
        async for chunk in llm.astream(messages):
            await msg.stream_token(chunk.content)
        
        await msg.update()
        
    except Exception as e:
        log.error(f"Chat error: {e}")
        await msg.stream_token(f"❌ Error: {str(e)}")
        await msg.update()


if __name__ == "__main__":
    from chainlit.cli import run_chainlit
    run_chainlit(__file__)

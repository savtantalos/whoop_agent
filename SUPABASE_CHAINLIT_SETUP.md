# Supabase + Chainlit Setup Guide

Complete guide to set up your WHOOP Agent with Supabase database and Chainlit chat UI.

## Why This Stack?

**Supabase**:
- PostgreSQL database (production-ready)
- Real-time subscriptions
- Auto-generated REST API
- Built-in auth (if needed later)
- **Free tier**: 500MB database, 2GB bandwidth, 50,000 monthly active users

**Chainlit**:
- Beautiful chat UI built for AI agents
- Perfect for LangChain/LangGraph
- Streaming responses
- File uploads, data visualization
- **100% free and open-source**

---

## Part 1: Supabase Setup (5 minutes)

### Step 1: Create Supabase Project

1. Go to https://supabase.com
2. Sign up / Log in
3. Click "New Project"
4. Fill in:
   - **Name**: `whoop-agent`
   - **Database Password**: (generate strong password)
   - **Region**: Choose closest to you
5. Click "Create new project" (takes ~2 minutes)

### Step 2: Run Database Schema

1. In Supabase dashboard, go to **SQL Editor**
2. Click "New query"
3. Copy the entire contents of `supabase_schema.sql`
4. Paste into the SQL editor
5. Click "Run" or press `Cmd/Ctrl + Enter`

You should see: ✅ Success. No rows returned

### Step 3: Get API Credentials

1. Go to **Project Settings** (gear icon)
2. Click **API** in sidebar
3. Copy these values:
   - **Project URL** (looks like: `https://xxxxx.supabase.co`)
   - **anon public** key (long string starting with `eyJ...`)

### Step 4: Add to Environment

Add to your `.env` file:

```env
SUPABASE_URL=https://xxxxx.supabase.co
SUPABASE_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

---

## Part 2: Install Dependencies

```bash
# Install Chainlit and Supabase
pip install -e .

# Or manually
pip install chainlit supabase
```

---

## Part 3: Run Chainlit UI

### Local Development

```bash
# Start Chainlit server
chainlit run chainlit_app.py -w

# Opens at http://localhost:8000
```

The `-w` flag enables watch mode (auto-reload on changes).

### First Run

1. Browser opens automatically to `http://localhost:8000`
2. You'll see welcome message with your current WHOOP status
3. Try these commands:
   - "Generate my daily plan"
   - "What was my recovery score today?"
   - "Should I train hard today?"
   - "What should I eat for breakfast?"

---

## Part 4: Deploy Chainlit (Optional)

### Option A: Chainlit Cloud (Easiest)

```bash
# Login to Chainlit
chainlit login

# Deploy
chainlit deploy
```

Follow prompts. Your app will be live at `https://your-app.chainlit.app`

**Cost**: Free tier available

### Option B: Docker + Cloud Run

```bash
# Build Docker image
docker build -t whoop-chainlit -f Dockerfile.chainlit .

# Deploy to Google Cloud Run
gcloud run deploy whoop-chainlit \
  --image whoop-chainlit \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

### Option C: Render.com

1. Create `Dockerfile.chainlit`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml ./
RUN pip install -e .

COPY . .

EXPOSE 8000

CMD ["chainlit", "run", "chainlit_app.py", "--host", "0.0.0.0", "--port", "8000"]
```

2. Push to GitHub
3. Connect to Render
4. Deploy as Web Service

---

## Features You Get

### 1. Chat Interface
- Ask questions about your WHOOP data
- Get AI-powered training advice
- Discuss meal planning and nutrition
- View your current status

### 2. Daily Plan Generation
Type: **"Generate my daily plan"**

The AI will:
- Analyze your recovery, sleep, and strain
- Create personalized training recommendations
- Provide detailed nutrition guidance
- Save to Supabase database

### 3. Data Queries
- **"What was my recovery score today?"** - See detailed recovery metrics
- **"Show my sleep"** - View sleep stages and quality
- **"Show my strain"** - Current strain and workouts
- **"Show history"** - Last 7 days of data

### 4. AI Conversation
Ask anything:
- "Should I do cardio or strength training today?"
- "What's a good pre-workout meal?"
- "Why is my recovery low?"
- "How can I improve my sleep?"

---

## Viewing Your Data in Supabase

### Table Editor

1. Go to Supabase dashboard
2. Click **Table Editor**
3. View tables:
   - **snapshots** - Daily WHOOP data
   - **daily_plans** - AI-generated plans
   - **conversations** - Chat history
   - **messages** - Individual messages

### SQL Queries

Go to **SQL Editor** and try:

```sql
-- View last 7 days of data
SELECT date, recovery_score, sleep_hours, strain 
FROM snapshots 
ORDER BY date DESC 
LIMIT 7;

-- Get today's plan
SELECT plan_text 
FROM daily_plans 
WHERE date = CURRENT_DATE;

-- View recovery trends
SELECT 
  date,
  recovery_score,
  hrv_rmssd,
  resting_heart_rate
FROM snapshots
WHERE date >= CURRENT_DATE - INTERVAL '30 days'
ORDER BY date DESC;
```

### API Access

Supabase auto-generates REST API:

```bash
# Get today's snapshot
curl "https://xxxxx.supabase.co/rest/v1/snapshots?date=eq.2024-01-15" \
  -H "apikey: YOUR_ANON_KEY"

# Get all plans
curl "https://xxxxx.supabase.co/rest/v1/daily_plans" \
  -H "apikey: YOUR_ANON_KEY"
```

---

## Customization

### Change Chainlit Theme

Edit `.chainlit/config.toml`:

```toml
[UI.theme.light.primary]
    main = "#F80061"  # Your brand color
    
[UI]
    name = "My WHOOP Coach"
    description = "Your personal AI fitness coach"
```

### Add Custom Commands

Edit `chainlit_app.py` and add to `main()` function:

```python
elif "nutrition" in user_message:
    await show_nutrition_tips()
```

### Modify AI Behavior

In `chat_with_ai()`, change the system prompt:

```python
system_prompt = """You are a professional fitness coach specializing in:
- Endurance training
- Plant-based nutrition
- Recovery optimization
"""
```

---

## Scheduled Daily Plans

### Option 1: Update scheduler.py

```python
# Add to scheduler.py
from integrations.supabase_client import SupabaseClient

supabase = SupabaseClient()

# After generating plan
supabase.save_plan(today, plan, snapshot)
```

### Option 2: Cloud Function (Supabase)

Create Supabase Edge Function:

```typescript
// supabase/functions/daily-plan/index.ts
import { serve } from "https://deno.land/std@0.168.0/http/server.ts"

serve(async (req) => {
  // Call your API to generate plan
  // Save to database
})
```

Schedule with Supabase Cron:

```sql
SELECT cron.schedule(
  'daily-whoop-plan',
  '0 7 * * *',
  $$
  SELECT net.http_post(
    url:='https://xxxxx.supabase.co/functions/v1/daily-plan',
    headers:='{"Content-Type": "application/json"}'::jsonb
  );
  $$
);
```

---

## Cost Breakdown

**Supabase Free Tier**:
- 500MB database ✅
- 2GB bandwidth/month ✅
- 50,000 monthly active users ✅
- Unlimited API requests ✅

**Chainlit**:
- 100% free (open-source) ✅
- Hosting costs depend on platform

**Total Monthly Cost**: $0 - $7
- $0 if self-hosted
- ~$7 if using Render/Railway

---

## Troubleshooting

### "SUPABASE_URL not found"
- Check `.env` file exists
- Verify variable names match exactly
- Restart your terminal/IDE

### "Failed to connect to Supabase"
- Verify Project URL is correct
- Check API key is the **anon public** key
- Ensure project is not paused (free tier)

### Chainlit won't start
```bash
# Reinstall
pip uninstall chainlit
pip install chainlit

# Check version
chainlit --version
```

### Database connection errors
- Check Supabase project is active
- Verify RLS policies are set correctly
- Check SQL schema ran successfully

---

## Next Steps

1. ✅ Set up Supabase database
2. ✅ Run Chainlit locally
3. ✅ Test chat interface
4. ✅ Generate a daily plan
5. ✅ View data in Supabase
6. 🚀 Deploy to production
7. 📅 Set up daily automation

**You now have a beautiful chat UI with cloud database storage!** 🎉

For questions or issues, check:
- Chainlit docs: https://docs.chainlit.io
- Supabase docs: https://supabase.com/docs

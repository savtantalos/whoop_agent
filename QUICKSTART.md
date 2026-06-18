# WHOOP Agent - Quick Start Guide

Get your AI-powered daily training and nutrition plans in 10 minutes!

## Prerequisites

- Python 3.9+
- WHOOP account with data
- Anthropic API key (Claude)
- Gmail account

## Step 1: Get API Keys

### Anthropic API Key (Required)
1. Go to https://console.anthropic.com/
2. Sign up or log in
3. Navigate to API Keys
4. Create a new key
5. Copy and save it

### WHOOP Developer Account (Required)
1. Go to https://developer.whoop.com/
2. Sign up for developer access
3. Create a new application
4. Copy your Client ID and Client Secret

### Gmail App Password (Required for Email)
1. Go to https://myaccount.google.com/security
2. Enable 2-Step Verification if not already enabled
3. Go to App passwords
4. Select "Mail" and "Other (Custom name)"
5. Generate password
6. Copy the 16-character password

## Step 2: Install

```bash
# Clone repository
git clone https://github.com/savtantalos/whoop_agent.git
cd whoop_agent

# Install dependencies
pip install -e .
```

## Step 3: Configure

```bash
# Copy example environment file
cp .env.example .env

# Edit with your credentials
nano .env  # or use any text editor
```

Add your credentials:
```env
ANTHROPIC_API_KEY=sk-ant-xxxxx
WHOOP_CLIENT_ID=your_client_id
WHOOP_CLIENT_SECRET=your_client_secret
GMAIL_ADDRESS=your.email@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
RECIPIENT_EMAIL=where_to_send@example.com
```

## Step 4: Authenticate with WHOOP

```bash
python -m whoop_agent.auth
```

This will:
1. Open your browser
2. Ask you to log in to WHOOP
3. Request permission to access your data
4. Save authentication tokens

## Step 5: Test It!

```bash
python scheduler.py
```

You should see:
- ✅ WHOOP data fetched
- ✅ AI plan generated
- ✅ Email sent
- ✅ File saved to `output/plan_YYYY-MM-DD.txt`

Check your email for the daily plan!

## Step 6: Deploy (Optional)

### Option A: Run Locally with Cron

```bash
# Edit crontab
crontab -e

# Add this line (runs daily at 7 AM)
0 7 * * * cd /path/to/whoop_agent && /path/to/python scheduler.py
```

### Option B: Deploy to Cloud

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed cloud deployment options.

**Recommended**: Render.com (easiest)
1. Push code to GitHub
2. Sign up at https://render.com
3. Connect your repository
4. Render auto-detects `render.yaml`
5. Add environment variables
6. Deploy!

## Troubleshooting

### "ANTHROPIC_API_KEY not found"
- Make sure `.env` file exists in project root
- Check the key is correctly formatted
- No quotes needed around the value

### "WHOOP authentication failed"
- Re-run: `python -m whoop_agent.auth`
- Check client ID and secret are correct
- Make sure you completed the OAuth flow

### "Email failed to send"
- Verify you're using Gmail app password (not regular password)
- Check 2FA is enabled on your Google account
- Ensure `GMAIL_APP_PASSWORD` has no spaces

### "No WHOOP data available"
- Make sure you have recent WHOOP data (wear your device!)
- Check your WHOOP subscription is active
- Try syncing your WHOOP device

## What's Next?

### View Your Output

**Email**: Check your inbox for the daily plan

**Text File**: 
```bash
cat output/plan_$(date +%Y-%m-%d).txt
```

**Database**:
```bash
sqlite3 data/whoop_agent.db "SELECT * FROM daily_plans ORDER BY date DESC LIMIT 1;"
```

### Customize Your Plan

Edit `scheduler.py` to customize the AI prompt:

```python
custom_request = """
Generate a plan focused on:
- Marathon training
- Vegetarian diet
- Morning workouts only
"""

plan = generate_daily_plan(snapshot, custom_request=custom_request)
```

### Set Up Automation

**Local (Cron)**:
```bash
crontab -e
# Add: 0 7 * * * cd /path/to/whoop_agent && python scheduler.py
```

**Cloud (Render)**:
- Automatic via `render.yaml` cron job
- Runs daily at 7 AM

**Cloud (Google Cloud Run)**:
```bash
./deploy-gcloud.sh
# Creates Cloud Scheduler job automatically
```

## Support

- 📖 Full docs: [README.md](README.md)
- 🚀 Deployment: [DEPLOYMENT.md](DEPLOYMENT.md)
- 🐛 Issues: https://github.com/savtantalos/whoop_agent/issues

Enjoy your AI-powered training coach! 🏃‍♂️💪

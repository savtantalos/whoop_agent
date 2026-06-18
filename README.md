# WHOOP Agent 🏃‍♂️💪

AI-powered daily training and nutrition coach that analyzes your WHOOP biometric data and generates personalized plans using Claude AI.

## Features

- 📊 **Automated WHOOP Data Analysis** - Fetches recovery, sleep, strain, and workout data
- 🤖 **AI-Powered Recommendations** - Uses Claude to generate personalized training and diet plans
- 📧 **Email Delivery** - Sends beautifully formatted daily plans to your inbox
- 🐳 **Containerized** - Deploy anywhere with Docker
- ☁️ **Cloud-Ready** - Deploy to Google Cloud Run, Render, Railway, or AWS
- 📅 **Scheduled Execution** - Automatic daily plan generation
- 💾 **Historical Tracking** - Stores all plans in SQLite database
- 🔌 **REST API** - Access your data programmatically

## Quick Start

### 1. Clone and Install

```bash
git clone https://github.com/savtantalos/whoop_agent.git
cd whoop_agent
pip install -e .
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your credentials
```

Required environment variables:
```env
# AI API
ANTHROPIC_API_KEY=your_anthropic_api_key

# WHOOP API
WHOOP_CLIENT_ID=your_whoop_client_id
WHOOP_CLIENT_SECRET=your_whoop_client_secret

# Email (Gmail)
GMAIL_ADDRESS=your.email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password
RECIPIENT_EMAIL=recipient@example.com
```

### 3. Authenticate with WHOOP

```bash
python -m whoop_agent.auth
```

Follow the OAuth flow to authorize the app. Tokens are saved to `.whoop_tokens.json`.

### 4. Generate Your First Plan

```bash
python scheduler.py
```

This will:
- Fetch your latest WHOOP data
- Generate an AI-powered training and diet plan
- Send it to your email
- Save it to `output/plan_YYYY-MM-DD.txt`

## Deployment

See **[DEPLOYMENT.md](DEPLOYMENT.md)** for detailed deployment guides.

### Quick Deploy Options

**Easiest**: Render.com (1-click deploy)
```bash
# Push to GitHub, connect to Render, deploy!
```

**Most Cost-Effective**: Google Cloud Run
```bash
./deploy-gcloud.sh
```

**Local/Self-Hosted**: Docker
```bash
docker-compose up -d
```

## Output Options

Your daily plans are delivered via:

1. **� Chainlit Chat UI** - Beautiful conversational interface (recommended!)
2. **�📧 Email** - HTML-formatted, sent automatically
3. **📁 Text Files** - Saved to `output/plan_YYYY-MM-DD.txt`
4. **🗄️ Database** - Supabase (PostgreSQL) or SQLite
5. **🔌 API** - REST endpoints (if using web deployment)

### Recommended: Chainlit + Supabase

Get a beautiful chat interface with cloud database:

```bash
# Install dependencies
pip install -e .

# Run Chainlit UI
chainlit run chainlit_app.py -w
```

See **[SUPABASE_CHAINLIT_SETUP.md](SUPABASE_CHAINLIT_SETUP.md)** for complete setup guide.

## API Endpoints

If deployed with FastAPI:

```bash
# Health check
GET /health

# Get today's snapshot
GET /api/snapshot/today

# Generate new plan
POST /api/plan/generate

# Get today's plan
GET /api/plan/today

# Get plan history
GET /api/plan/history?days=7

# Send email
POST /api/email/send
```

## Project Structure

```
whoop_agent/
├── whoop_agent/          # Core package
│   ├── agent.py          # LangGraph AI agent
│   ├── client.py         # WHOOP API client
│   ├── auth.py           # OAuth authentication
│   ├── models.py         # Data models
│   └── notifier.py       # Email sender
├── api/                  # FastAPI web service
│   ├── main.py           # API endpoints
│   ├── services.py       # Business logic
│   ├── database.py       # SQLite operations
│   └── models.py         # API models
├── tests/                # Test suite
├── scheduler.py          # Daily execution script
├── Dockerfile            # Container definition
├── docker-compose.yml    # Local deployment
└── DEPLOYMENT.md         # Deployment guide
```

## How It Works

1. **Data Collection**: Fetches your latest WHOOP data (recovery, sleep, strain, workouts)
2. **AI Analysis**: Claude analyzes your biometrics using LangGraph agent with tool calls
3. **Plan Generation**: Creates personalized training and nutrition recommendations
4. **Delivery**: Sends via email and saves to database/files
5. **Scheduling**: Runs automatically daily via cron/scheduler

## Development

### Running Tests

```bash
pytest
```

### Code Formatting

```bash
black .
```

### Linting

```bash
ruff check .
```

### Type Checking

```bash
mypy .
```

## Configuration

See `.env.example` for all available configuration options.

### Gmail Setup

1. Enable 2-Factor Authentication on your Google account
2. Go to Google Account → Security → App passwords
3. Generate an app password for "Mail"
4. Use the 16-character password in `GMAIL_APP_PASSWORD`

### WHOOP API Setup

1. Register at https://developer.whoop.com
2. Create an application
3. Get your Client ID and Client Secret
4. Add to `.env`

## Troubleshooting

**Email not sending?**
- Verify Gmail app password (not your regular password)
- Check 2FA is enabled
- Ensure `SEND_EMAIL=true`

**WHOOP auth failing?**
- Re-run: `python -m whoop_agent.auth`
- Check client ID/secret are correct
- Verify `.whoop_tokens.json` exists

**Docker issues?**
- Check logs: `docker-compose logs`
- Verify environment variables
- Ensure `.whoop_tokens.json` is mounted

## License

MIT License

## Contributing

Contributions welcome! Please submit a Pull Request.

## Support

For issues and questions, please open a GitHub issue.

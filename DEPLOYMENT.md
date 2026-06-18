# WHOOP Agent Deployment Guide

This guide covers multiple deployment options for running your WHOOP Agent in the cloud with automated daily execution.

## 📊 Output Options

Your daily plans are delivered via:
1. **Email** - Sent automatically to your inbox (HTML formatted)
2. **Text Files** - Saved to `output/plan_YYYY-MM-DD.txt`
3. **API Endpoints** - Access via REST API (if using web deployment)
4. **Database** - Stored in SQLite for historical access

---

## 🚀 Deployment Options Comparison

| Platform | Cost/Month | Setup Difficulty | Best For |
|----------|-----------|------------------|----------|
| **Google Cloud Run** | $1-2 | Medium | Serverless, pay-per-use |
| **Render** | $0-7 | Easy | Simple deployment, cron jobs |
| **Railway** | $5 | Easy | Quick setup, good DX |
| **Local Docker** | $0 | Easy | Full control, own hardware |
| **AWS ECS** | $10-20 | Hard | Enterprise, scalability |

---

## 1️⃣ Google Cloud Run (Recommended)

**Best for**: Cost-effective serverless deployment with automatic scaling

### Prerequisites
- Google Cloud account
- `gcloud` CLI installed

### Setup Steps

```bash
# 1. Install Google Cloud SDK
# https://cloud.google.com/sdk/docs/install

# 2. Login and set project
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# 3. Enable required APIs
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
gcloud services enable cloudscheduler.googleapis.com

# 4. Build and deploy
chmod +x deploy-gcloud.sh
./deploy-gcloud.sh
```

### Set Environment Variables

```bash
gcloud run services update whoop-agent \
  --region=us-central1 \
  --set-env-vars="ANTHROPIC_API_KEY=your_key" \
  --set-env-vars="WHOOP_CLIENT_ID=your_id" \
  --set-env-vars="WHOOP_CLIENT_SECRET=your_secret" \
  --set-env-vars="GMAIL_ADDRESS=your_email" \
  --set-env-vars="GMAIL_APP_PASSWORD=your_app_password" \
  --set-env-vars="RECIPIENT_EMAIL=your_recipient"
```

### Schedule Daily Execution

The deployment script automatically creates a Cloud Scheduler job that runs at 7 AM daily.

**Cost Estimate**: ~$1-2/month (mostly free tier)

---

## 2️⃣ Render.com

**Best for**: Easiest deployment with built-in cron jobs

### Setup Steps

1. **Create Render account** at https://render.com

2. **Connect GitHub repository**
   - Push your code to GitHub
   - Connect repository in Render dashboard

3. **Deploy using Blueprint**
   - Render will auto-detect `render.yaml`
   - Set environment variables in dashboard
   - Deploy!

4. **Configure Cron Job**
   - Render automatically creates cron service from `render.yaml`
   - Runs daily at 7 AM

### Environment Variables to Set
```
ANTHROPIC_API_KEY
WHOOP_CLIENT_ID
WHOOP_CLIENT_SECRET
GMAIL_ADDRESS
GMAIL_APP_PASSWORD
RECIPIENT_EMAIL
```

**Cost**: Free tier available, or $7/month for always-on service

---

## 3️⃣ Railway.app

**Best for**: Developer-friendly deployment with great DX

### Setup Steps

1. **Create Railway account** at https://railway.app

2. **Deploy from GitHub**
   ```bash
   # Install Railway CLI
   npm install -g @railway/cli
   
   # Login
   railway login
   
   # Initialize project
   railway init
   
   # Deploy
   railway up
   ```

3. **Set Environment Variables**
   - Go to Railway dashboard
   - Add all required environment variables
   - Railway auto-detects Dockerfile

4. **Add Cron Job**
   - Create new service in Railway
   - Set start command: `python scheduler.py`
   - Use Railway's cron plugin or external service like cron-job.org

**Cost**: $5/month (includes $5 credit)

---

## 4️⃣ Local Docker (Self-Hosted)

**Best for**: Running on your own server/VPS or local machine

### Setup Steps

```bash
# 1. Build the image
docker-compose build

# 2. Run the service
docker-compose up -d

# 3. Test it works
curl http://localhost:8080/health

# 4. Generate a plan manually
docker-compose exec whoop-agent python scheduler.py
```

### Schedule with Cron (Linux/Mac)

```bash
# Edit crontab
crontab -e

# Add this line (runs daily at 7 AM)
0 7 * * * cd /path/to/whoop_agent && docker-compose exec -T whoop-agent python scheduler.py
```

### Schedule with Task Scheduler (Windows)

1. Open Task Scheduler
2. Create Basic Task
3. Trigger: Daily at 7:00 AM
4. Action: Start a program
5. Program: `docker-compose`
6. Arguments: `exec -T whoop-agent python scheduler.py`
7. Start in: `C:\path\to\whoop_agent`

**Cost**: $0 (uses your own hardware)

---

## 5️⃣ AWS ECS/Fargate

**Best for**: Enterprise deployments, high availability

### Setup Steps

```bash
# 1. Install AWS CLI
# https://aws.amazon.com/cli/

# 2. Configure AWS
aws configure

# 3. Create ECR repository
aws ecr create-repository --repository-name whoop-agent

# 4. Build and push image
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com

docker build -t whoop-agent .
docker tag whoop-agent:latest YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/whoop-agent:latest
docker push YOUR_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/whoop-agent:latest

# 5. Create ECS task definition and service
# Use AWS Console or CLI to create Fargate task

# 6. Schedule with EventBridge
# Create EventBridge rule with cron expression: cron(0 7 * * ? *)
```

**Cost**: ~$10-20/month depending on usage

---

## 📧 Email Configuration

All deployment options require Gmail SMTP configuration:

### Get Gmail App Password

1. Go to Google Account settings
2. Security → 2-Step Verification (enable if not already)
3. App passwords → Generate new app password
4. Select "Mail" and "Other (Custom name)"
5. Copy the 16-character password

### Environment Variables

```env
GMAIL_ADDRESS=your.email@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx  # 16-character app password
RECIPIENT_EMAIL=recipient@example.com   # Where to send the plan
```

---

## 📁 Accessing Output

### Option 1: Email (Recommended)
- Automatically sent daily
- HTML formatted for easy reading
- No additional setup needed

### Option 2: API Endpoints
If using web deployment (FastAPI):

```bash
# Get today's plan
curl https://your-app-url.com/api/plan/today

# Generate new plan
curl -X POST https://your-app-url.com/api/plan/generate

# Get plan history
curl https://your-app-url.com/api/plan/history?days=7

# Send email manually
curl -X POST https://your-app-url.com/api/email/send
```

### Option 3: Local Files
Plans are saved to `output/plan_YYYY-MM-DD.txt`

For Docker deployments, mount the output directory:
```yaml
volumes:
  - ./output:/app/output
```

### Option 4: Database
Plans are stored in SQLite database at `data/whoop_agent.db`

Access with any SQLite client:
```bash
sqlite3 data/whoop_agent.db "SELECT date, plan_text FROM daily_plans ORDER BY date DESC LIMIT 1;"
```

---

## 🔧 Testing Your Deployment

### Test Locally First

```bash
# 1. Install dependencies
pip install -e .

# 2. Set environment variables
cp .env.example .env
# Edit .env with your credentials

# 3. Run scheduler
python scheduler.py
```

### Test Docker Build

```bash
docker-compose up --build
```

### Test API Endpoints

```bash
# Health check
curl http://localhost:8080/health

# Generate plan
curl -X POST http://localhost:8080/api/plan/generate
```

---

## 🎯 Recommended Setup

**For most users**: Use **Render.com**
- Easiest setup
- Built-in cron jobs
- Free tier available
- Automatic deployments from GitHub

**For cost-conscious**: Use **Google Cloud Run**
- Pay only when running (~5 min/day)
- Extremely cheap ($1-2/month)
- Serverless, no maintenance

**For full control**: Use **Local Docker**
- Run on your own hardware
- Complete control
- $0 cost

---

## 🆘 Troubleshooting

### Email not sending
- Verify Gmail app password (not regular password)
- Check 2FA is enabled on Google account
- Ensure `SEND_EMAIL=true` in environment

### WHOOP authentication fails
- Re-run authentication: `python -m whoop_agent.auth`
- Check `.whoop_tokens.json` exists
- Verify client ID and secret are correct

### Container fails to start
- Check logs: `docker-compose logs`
- Verify all environment variables are set
- Ensure `.whoop_tokens.json` is mounted

### Scheduler not running
- Check cron syntax
- Verify timezone settings
- Check service logs for errors

---

## 📝 Next Steps

1. Choose your deployment platform
2. Set up environment variables
3. Deploy the container
4. Configure daily scheduling
5. Test with a manual run
6. Verify email delivery
7. Check output files/database

Your daily WHOOP training and diet plans will now be generated automatically!

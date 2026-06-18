#!/bin/bash

set -e

PROJECT_ID="your-gcp-project-id"
REGION="us-central1"
SERVICE_NAME="whoop-agent"

echo "Deploying WHOOP Agent to Google Cloud Run..."

gcloud builds submit --config cloudbuild.yaml

echo "Creating Cloud Scheduler job for daily execution..."

gcloud scheduler jobs create http whoop-daily-plan \
  --location=$REGION \
  --schedule="0 7 * * *" \
  --time-zone="America/New_York" \
  --uri="https://${SERVICE_NAME}-${PROJECT_ID}.a.run.app/api/plan/generate" \
  --http-method=POST \
  --oidc-service-account-email="${SERVICE_NAME}@${PROJECT_ID}.iam.gserviceaccount.com" \
  --description="Generate daily WHOOP training and diet plan" \
  || echo "Scheduler job already exists"

echo "Deployment complete!"
echo "Service URL: https://${SERVICE_NAME}-${PROJECT_ID}.a.run.app"

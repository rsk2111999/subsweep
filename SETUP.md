# SubSweep — Setup Guide

## Prerequisites
- Python 3.9+
- A Google Cloud project

---

## Step 1: Google Cloud Setup (one-time)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (e.g. "SubSweep")
3. Enable the **Gmail API**: APIs & Services → Enable APIs → search "Gmail API"
4. Create OAuth credentials:
   - APIs & Services → Credentials → Create Credentials → OAuth client ID
   - Application type: **Web application**
   - Authorized redirect URIs: `http://localhost:5000/auth/callback`
5. Download the JSON → save as `client_secrets.json` in this folder

---

## Step 2: Local Setup

```bash
cd subscription-scanner

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and set FLASK_SECRET_KEY to a random string

# Run
python app.py
```

Open http://localhost:5000

---

## Step 3: Test the flow

1. Click "Connect Gmail"
2. Authorize with your Google account
3. Click "Start Scan" on the dashboard
4. Wait ~15–30 seconds for results
5. Use "Unsubscribe" buttons to opt out

---

## Deployment (to sell as SaaS)

### Option A: Railway / Render (easiest)
1. Push to GitHub
2. Connect repo to Railway or Render
3. Set env vars in dashboard
4. Update `REDIRECT_URI` to your production domain
5. Add production domain to Google OAuth authorized URIs

### Option B: Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "app:app", "--bind", "0.0.0.0:8000"]
```

---

## Notes

- Sessions are in-memory by default. For production, use Flask-Session with Redis.
- Rate limits: Gmail API allows 250 quota units/second. The scan uses ~1 unit/message.
- The app requests minimal scopes: `gmail.readonly` + `gmail.send` (for mailto unsubscribes).

# SubSweep

**Find and kill every forgotten subscription in your Gmail inbox.**

SubSweep scans your inbox for active subscriptions and lets you unsubscribe in one click — no manual searching, no account needed beyond Gmail OAuth.

![SubSweep landing page](https://placehold.co/860x400/0f0f13/6c63ff?text=SubSweep)

---

## Features

- **Smart scan** — detects subscriptions via `List-Unsubscribe` email headers + billing keywords across your last 500 emails
- **3-tier unsubscribe** — one-click POST (RFC 8058) → mailto → manual URL fallback
- **Filter & search** — filter by one-click eligible, pending, or search by name/domain
- **Privacy first** — read-only Gmail scope, nothing stored server-side, session-only data

---

## Quick Start

### 1. Clone
```bash
git clone https://github.com/YOUR_USERNAME/subsweep.git
cd subsweep
```

### 2. Install
```bash
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Set up Google OAuth (one-time, ~5 min)

1. Go to [Google Cloud Console](https://console.cloud.google.com/) → create a project
2. **APIs & Services** → Enable **Gmail API**
3. **Credentials** → Create Credentials → **OAuth 2.0 Client ID** → Web application
4. Add `http://localhost:5000/auth/callback` to Authorized redirect URIs
5. Download JSON → save as `client_secrets.json` in the project root

### 4. Configure & run
```bash
cp .env.example .env
# Edit .env — set FLASK_SECRET_KEY to any long random string

python app.py
```

Open **http://localhost:5000**, connect your Gmail, and start scanning.

---

## How unsubscription works

| Method | When used | How |
|--------|-----------|-----|
| **One-click** (RFC 8058) | Email has `List-Unsubscribe-Post` header | HTTP POST — instant, no redirect |
| **Mailto** | Email has `mailto:` in `List-Unsubscribe` | Sends unsubscribe email via your Gmail |
| **Manual URL** | Email has only an HTTP link | Opens unsubscribe page in new tab |

---

## Project structure

```
subsweep/
├── app.py            # Flask routes
├── auth.py           # Google OAuth
├── scanner.py        # Gmail scan + unsubscribe logic
├── requirements.txt
├── .env.example
├── templates/
│   ├── index.html    # Landing page
│   └── dashboard.html
└── static/
    ├── style.css
    └── app.js
```

---

## Deploying (to share with others)

### Railway / Render (easiest)
1. Push to GitHub
2. Connect repo in [Railway](https://railway.app) or [Render](https://render.com)
3. Set env vars: `FLASK_SECRET_KEY`, `GOOGLE_CLIENT_SECRETS` (paste JSON contents), `REDIRECT_URI`
4. Add your production domain to Google OAuth's authorized redirect URIs

### Docker
```bash
docker build -t subsweep .
docker run -p 5000:5000 --env-file .env subsweep
```

---

## Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `FLASK_SECRET_KEY` | Yes | Random string for session signing |
| `GOOGLE_CLIENT_SECRETS` | Yes | Path to `client_secrets.json` (default: `client_secrets.json`) |
| `REDIRECT_URI` | Yes | OAuth callback URL (default: `http://localhost:5000/auth/callback`) |

---

## Gmail scopes requested

- `gmail.readonly` — to read email headers during scan
- `gmail.send` — to send mailto-based unsubscribe requests

No email content is read or stored. Only headers (`From`, `Subject`, `Date`, `List-Unsubscribe`) are accessed.

---

## License

MIT

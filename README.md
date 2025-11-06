# WhatsApp ↔ Teams AI Agent

A production-ready FastAPI service that connects WhatsApp to Microsoft Teams via an AI agent powered by OpenAI and smolagents.

## Features

- 📱 **WhatsApp Integration**: Receive and send messages via WhatsApp Cloud API
- 🤖 **AI Agent**: Uses OpenAI GPT-4 with smolagents to parse intents and execute tools
- 📅 **Teams Meetings**: List upcoming Teams meetings and create new ones
- 🔐 **OAuth 2.0**: Secure Microsoft Graph authentication with PKCE
- 🔒 **Security**: HMAC signature validation for WhatsApp webhooks
- ☁️ **Vercel Ready**: Compatible with Vercel Serverless Functions

## Project Structure

```
app/
  main.py                # FastAPI app + routes
  config.py              # Settings and environment variables
  auth_ms.py             # MSAL PKCE + token caching
  clients/
    graph_client.py      # Microsoft Graph API calls
    whatsapp_client.py   # WhatsApp Cloud API client
  agents/
    orchestrator.py      # smolagents Agent + tool registration
  tools/
    teams_tools.py       # smolagents Tools: get_next_meetings, create_meeting
    util_tools.py        # Date/time parsing utilities
  models/
    schemas.py           # Pydantic models
    db.py                # SQLAlchemy models and session management
  utils/
    verify_meta.py       # Webhook signature verification
    time.py              # Timezone helpers
```

## Setup

### 1. Prerequisites

- Python 3.11+
- WhatsApp Cloud API account
- Microsoft Azure App Registration
- OpenAI API key

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Required variables:
- `OPENAI_API_KEY`: Your OpenAI API key
- `WHATSAPP_PHONE_NUMBER_ID`: WhatsApp Business Phone Number ID
- `WHATSAPP_TOKEN`: WhatsApp Permanent Access Token
- `WHATSAPP_VERIFY_TOKEN`: Token for webhook verification (GET)
- `WHATSAPP_APP_SECRET`: Secret for HMAC signature validation
- `MS_CLIENT_ID`: Microsoft Azure App Client ID
- `MS_TENANT_ID`: Azure Tenant ID (use "common" for multi-tenant)
- `MS_AUTHORITY`: `https://login.microsoftonline.com/${MS_TENANT_ID}`
- `MS_REDIRECT_URI`: OAuth callback URL (e.g., `https://yourdomain.com/api/auth/ms/callback`)
- `APP_BASE_URL`: Your application base URL
- `DATABASE_URL`: Database connection string (SQLite or PostgreSQL)

### 4. Microsoft Azure Setup

1. Create an Azure App Registration
2. Configure redirect URI: `https://yourdomain.com/api/auth/ms/callback`
3. Enable "Public client flows" (for PKCE)
4. Add API permissions: `Calendars.ReadWrite`, `offline_access`
5. Grant admin consent if needed

### 5. WhatsApp Setup

1. Set up WhatsApp Cloud API webhook
2. Configure webhook URL: `https://yourdomain.com/api/whatsapp`
3. Set verify token (must match `WHATSAPP_VERIFY_TOKEN`)
4. Subscribe to `messages` events

### 6. Run Locally

```bash
uvicorn app.main:app --reload --port 8000
```

### 7. Deploy to Vercel

```bash
vercel deploy
```

Make sure to set all environment variables in Vercel dashboard.

## API Routes

- `GET /api/whatsapp` - WhatsApp webhook verification
- `POST /api/whatsapp` - WhatsApp webhook handler
- `GET /api/auth/ms/start` - Start Microsoft OAuth flow
- `GET /api/auth/ms/callback` - OAuth callback handler
- `GET /healthz` - Health check

## Usage

1. **Onboarding**: Send any message to the WhatsApp number. You'll receive an authentication link.
2. **Authenticate**: Click the link, sign in with Microsoft, and authorize the app.
3. **List Meetings**: Send messages like:
   - "¿Cuáles son mis próximas reuniones?"
   - "Show me my next Teams meetings"
4. **Create Meeting**: Send messages like:
   - "Create a meeting tomorrow 10am-10:30am with john@example.com"
   - "Schedule a meeting for next Monday 2pm with team@company.com"

## Security Notes

- All WhatsApp webhooks are validated with HMAC SHA256 signatures
- OAuth uses PKCE for enhanced security
- Tokens are stored securely in the database
- Refresh tokens are used automatically when access tokens expire

## Database

The application uses SQLAlchemy with support for SQLite (development) and PostgreSQL (production).

To initialize the database:
```python
from app.models.db import init_db
init_db()
```

## License

MIT


# WhatsApp Chat API

A simple FastAPI backend that simulates a WhatsApp-style chat system. It receives a message, decides which agent type should handle it (sales, support, or general), generates a reply, and saves everything to a SQLite database.

## Setup

1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. The secret token is already set as: `sk-whatsapp-secret-2026`
3. Install dependencies and run:
   ```bash
   pip install -r requirements.txt
   uvicorn main:app --reload
   ```

## Environment Variables

See `.env.example` for all required variables:
```
SECRET_TOKEN=your_secret_token_here
```

The token used for this project is `sk-whatsapp-secret-2026`.

## Auth

The `/webhook/whatsapp` endpoint is protected with a bearer token. Include this header in requests:
```
Authorization: Bearer sk-whatsapp-secret-2026
```
Requests without a valid token will be rejected with a 401 error.

## Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/webhook/whatsapp` | Bearer token | Receive an incoming message |
| POST | `/simulate` | None | Test the flow without a token (auto-generates event_id) |
| GET | `/sessions` | None | List all sessions |
| GET | `/sessions/{id}/messages` | None | Messages for a given session |

> `/sessions/{id}/messages` — replace `{id}` with the session ID number (e.g. `/sessions/1/messages`). Sessions are per user — the same user always reuses the same session ID.

## Test

```bash
# Simulate a message (no auth needed)
curl -X POST http://localhost:8000/simulate \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user_123", "message": "I want to know the price"}'

# Webhook (requires token)
curl -X POST http://localhost:8000/webhook/whatsapp \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer sk-whatsapp-secret-2026" \
  -d '{"event_id": "evt_001", "user_id": "user_123", "message": "I have a problem"}'

# View all sessions
curl http://localhost:8000/sessions

# View messages for a session
curl http://localhost:8000/sessions/1/messages
```

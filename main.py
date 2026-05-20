import sqlite3
import uuid
from datetime import datetime
from contextlib import contextmanager

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from dotenv import load_dotenv
import os

load_dotenv()

SECRET_TOKEN = os.getenv("SECRET_TOKEN", "")

app = FastAPI()
security = HTTPBearer()

DB_PATH = "chat.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT,
            agent TEXT,
            last_active TEXT
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            role TEXT,
            content TEXT,
            event_id TEXT UNIQUE
        );
    """)
    conn.commit()
    conn.close()


@app.on_event("startup")
def startup():
    init_db()


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials.credentials != SECRET_TOKEN:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    return credentials.credentials


REPLIES = {
    "sales": "Thanks for your interest. Can you share what you are looking for?",
    "support": "Sorry you are facing this issue. Can you describe it a bit more?",
    "general": "Happy to help. What would you like to know?",
}

def generate_reply(agent: str, message: str) -> str:
    return REPLIES[agent]


def route_agent(message: str) -> str:
    msg = message.lower()
    if any(w in msg for w in ["price", "buy", "cost", "product", "interested", "pricing"]):
        return "sales"
    elif any(w in msg for w in ["problem", "issue", "error", "broken", "complaint"]):
        return "support"
    return "general"


def process_message(user_id: str, message: str, event_id: str, db: sqlite3.Connection) -> dict:
    agent = route_agent(message)
    reply = generate_reply(agent, message)
    now = datetime.utcnow().isoformat()

    row = db.execute("SELECT id FROM sessions WHERE user_id = ?", (user_id,)).fetchone()
    if row:
        session_id = row["id"]
        db.execute("UPDATE sessions SET agent = ?, last_active = ? WHERE id = ?", (agent, now, session_id))
    else:
        cur = db.execute(
            "INSERT INTO sessions (user_id, agent, last_active) VALUES (?, ?, ?)",
            (user_id, agent, now),
        )
        session_id = cur.lastrowid

    db.execute(
        "INSERT OR IGNORE INTO messages (session_id, role, content, event_id) VALUES (?, ?, ?, ?)",
        (session_id, "user", message, event_id),
    )
    db.execute(
        "INSERT INTO messages (session_id, role, content, event_id) VALUES (?, ?, ?, NULL)",
        (session_id, "assistant", reply),
    )
    db.commit()

    return {"session_id": session_id, "agent": agent, "reply": reply}


class WebhookPayload(BaseModel):
    event_id: str
    user_id: str
    message: str


class SimulatePayload(BaseModel):
    user_id: str
    message: str


@app.post("/webhook/whatsapp")
def webhook(payload: WebhookPayload, db: sqlite3.Connection = Depends(get_db), _: str = Depends(verify_token)):
    return process_message(payload.user_id, payload.message, payload.event_id, db)


@app.post("/simulate")
def simulate(payload: SimulatePayload, db: sqlite3.Connection = Depends(get_db)):
    event_id = str(uuid.uuid4())
    return process_message(payload.user_id, payload.message, event_id, db)


@app.get("/sessions")
def list_sessions(db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("SELECT * FROM sessions ORDER BY last_active DESC").fetchall()
    return [dict(r) for r in rows]


@app.get("/sessions/{session_id}/messages")
def list_messages(session_id: int, db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute(
        "SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC", (session_id,)
    ).fetchall()
    return [dict(r) for r in rows]

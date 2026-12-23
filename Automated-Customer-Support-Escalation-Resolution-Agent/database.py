import os
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_DIR = os.path.join(BASE_DIR, "database")
DB_PATH = os.path.join(DB_DIR, "support_agent.db")


def get_db():
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def execute(query, params=(), commit=True):
    with get_db() as conn:
        cur = conn.execute(query, params)
        if commit:
            conn.commit()
        return cur


def query_all(query, params=()):
    with get_db() as conn:
        return conn.execute(query, params).fetchall()


def query_one(query, params=()):
    with get_db() as conn:
        return conn.execute(query, params).fetchone()


def init_db(seed=True):
    os.makedirs(DB_DIR, exist_ok=True)
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS admin (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS support_agents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                department TEXT NOT NULL,
                available INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                subject TEXT NOT NULL,
                description TEXT NOT NULL,
                intent TEXT,
                sentiment TEXT,
                priority TEXT NOT NULL,
                ai_priority TEXT,
                status TEXT NOT NULL DEFAULT 'Open',
                assigned_agent_id INTEGER,
                ai_reply_count INTEGER DEFAULT 0,
                auto_response TEXT,
                suggested_solution TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                closed_at TEXT,
                FOREIGN KEY(user_id) REFERENCES users(id),
                FOREIGN KEY(assigned_agent_id) REFERENCES support_agents(id)
            );

            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id INTEGER NOT NULL,
                sender TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(complaint_id) REFERENCES complaints(id)
            );

            CREATE TABLE IF NOT EXISTS escalations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id INTEGER NOT NULL,
                reason TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                escalated_at TEXT NOT NULL,
                resolved_at TEXT,
                FOREIGN KEY(complaint_id) REFERENCES complaints(id)
            );
            """
        )
        if seed:
            seed_data(conn)


def seed_data(conn):
    now = datetime.utcnow()
    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        users = [
            ("Aarav Sharma", "aarav@example.com", "customer123"),
            ("Meera Kapoor", "meera@example.com", "customer123"),
            ("Riya Patel", "riya@example.com", "customer123"),
        ]
        conn.executemany(
            "INSERT INTO users(name,email,password_hash,created_at) VALUES(?,?,?,?)",
            [(n, e, generate_password_hash(p), now.isoformat()) for n, e, p in users],
        )

    if conn.execute("SELECT COUNT(*) FROM admin").fetchone()[0] == 0:
        conn.execute(
            "INSERT INTO admin(username,password_hash,created_at) VALUES(?,?,?)",
            ("admin", generate_password_hash("admin123"), now.isoformat()),
        )

    if conn.execute("SELECT COUNT(*) FROM support_agents").fetchone()[0] == 0:
        agents = [
            ("Neha Singh", "neha.support@example.com", "Billing", 1),
            ("Kabir Khan", "kabir.support@example.com", "Security", 1),
            ("Isha Rao", "isha.support@example.com", "Technical", 1),
        ]
        conn.executemany(
            "INSERT INTO support_agents(name,email,department,available) VALUES(?,?,?,?)",
            agents,
        )

    if conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0] == 0:
        uid = conn.execute("SELECT id FROM users WHERE email='aarav@example.com'").fetchone()[0]
        aid = conn.execute("SELECT id FROM support_agents WHERE department='Billing'").fetchone()[0]
        samples = [
            (
                "CMP-20260708-0001",
                uid,
                "Billing",
                "Payment failed but amount deducted",
                "My payment failed and money was deducted. I need a refund urgently.",
                "billing_refund",
                "Negative",
                "High",
                "Critical",
                "Escalated",
                aid,
                2,
                "We found a billing risk and escalated this to a specialist.",
                "Verify transaction reference, check payment gateway status, and initiate refund workflow.",
                (now - timedelta(days=2)).isoformat(),
                now.isoformat(),
                None,
            ),
            (
                "CMP-20260708-0002",
                uid,
                "Technical",
                "Cannot reset password",
                "The reset password link expired before I could use it.",
                "account_access",
                "Neutral",
                "Medium",
                "Medium",
                "In Progress",
                None,
                1,
                "Please request a fresh reset link and use it within 15 minutes.",
                "Invalidate old tokens, send new reset link, and confirm email delivery.",
                (now - timedelta(days=1)).isoformat(),
                now.isoformat(),
                None,
            ),
        ]
        conn.executemany(
            """
            INSERT INTO complaints(
                complaint_id,user_id,category,subject,description,intent,sentiment,priority,
                ai_priority,status,assigned_agent_id,ai_reply_count,auto_response,
                suggested_solution,created_at,updated_at,closed_at
            ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            samples,
        )
        c1 = conn.execute("SELECT id FROM complaints WHERE complaint_id='CMP-20260708-0001'").fetchone()[0]
        conn.execute(
            "INSERT INTO escalations(complaint_id,reason,status,escalated_at) VALUES(?,?,?,?)",
            (c1, "Negative sentiment; High priority; keyword refund/payment failed", "Pending", now.isoformat()),
        )
        conn.executemany(
            "INSERT INTO chat_history(complaint_id,sender,message,created_at) VALUES(?,?,?,?)",
            [
                (c1, "customer", "My payment failed and amount was deducted.", now.isoformat()),
                (c1, "ai", "I understand this is urgent. I have escalated it to billing support.", now.isoformat()),
            ],
        )


if __name__ == "__main__":
    init_db(seed=True)
    print(f"Database initialized at {DB_PATH}")

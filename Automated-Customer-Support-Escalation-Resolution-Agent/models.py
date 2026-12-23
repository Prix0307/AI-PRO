from datetime import datetime
from database import execute, query_all, query_one


def now_iso():
    return datetime.utcnow().isoformat(timespec="seconds")


def generate_complaint_id(next_id=None):
    stamp = datetime.utcnow().strftime("%Y%m%d")
    number = next_id or 1
    return f"CMP-{stamp}-{number:04d}"


def next_complaint_id():
    row = query_one("SELECT seq FROM sqlite_sequence WHERE name='complaints'")
    return generate_complaint_id((row["seq"] + 1) if row else 1)


def get_user_by_email(email):
    return query_one("SELECT * FROM users WHERE email=?", (email.lower(),))


def get_admin(username):
    return query_one("SELECT * FROM admin WHERE username=?", (username,))


def create_user(name, email, password_hash):
    execute(
        "INSERT INTO users(name,email,password_hash,created_at) VALUES(?,?,?,?)",
        (name, email.lower(), password_hash, now_iso()),
    )


def create_complaint(data):
    complaint_id = next_complaint_id()
    execute(
        """
        INSERT INTO complaints(
            complaint_id,user_id,category,subject,description,intent,sentiment,priority,
            ai_priority,status,ai_reply_count,auto_response,suggested_solution,created_at,updated_at
        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            complaint_id,
            data["user_id"],
            data["category"],
            data["subject"],
            data["description"],
            data["intent"],
            data["sentiment"],
            data["priority"],
            data["ai_priority"],
            data["status"],
            data.get("ai_reply_count", 0),
            data["auto_response"],
            data["suggested_solution"],
            now_iso(),
            now_iso(),
        ),
    )
    return query_one("SELECT * FROM complaints WHERE complaint_id=?", (complaint_id,))


def add_chat(complaint_db_id, sender, message):
    execute(
        "INSERT INTO chat_history(complaint_id,sender,message,created_at) VALUES(?,?,?,?)",
        (complaint_db_id, sender, message, now_iso()),
    )


def add_escalation(complaint_db_id, reason):
    existing = query_one(
        "SELECT id FROM escalations WHERE complaint_id=? AND status='Pending'",
        (complaint_db_id,),
    )
    if not existing:
        execute(
            "INSERT INTO escalations(complaint_id,reason,status,escalated_at) VALUES(?,?,?,?)",
            (complaint_db_id, reason, "Pending", now_iso()),
        )


def get_user_complaints(user_id):
    return query_all(
        "SELECT * FROM complaints WHERE user_id=? ORDER BY created_at DESC",
        (user_id,),
    )


def get_complaint(complaint_id):
    return query_one("SELECT * FROM complaints WHERE id=?", (complaint_id,))


def get_chats(complaint_id):
    return query_all(
        "SELECT * FROM chat_history WHERE complaint_id=? ORDER BY created_at ASC",
        (complaint_id,),
    )


def all_complaints(status=None, search=None):
    sql = """
        SELECT c.*, u.name AS customer_name, u.email AS customer_email, a.name AS agent_name
        FROM complaints c
        JOIN users u ON u.id = c.user_id
        LEFT JOIN support_agents a ON a.id = c.assigned_agent_id
        WHERE 1=1
    """
    params = []
    if status:
        sql += " AND c.status=?"
        params.append(status)
    if search:
        sql += " AND (c.complaint_id LIKE ? OR c.subject LIKE ? OR u.email LIKE ?)"
        term = f"%{search}%"
        params.extend([term, term, term])
    sql += " ORDER BY c.created_at DESC"
    return query_all(sql, params)


def agents():
    return query_all("SELECT * FROM support_agents ORDER BY name")


def update_complaint_status(complaint_id, status, agent_id=None):
    closed_at = now_iso() if status == "Closed" else None
    execute(
        "UPDATE complaints SET status=?, assigned_agent_id=COALESCE(?,assigned_agent_id), updated_at=?, closed_at=? WHERE id=?",
        (status, agent_id, now_iso(), closed_at, complaint_id),
    )
    if status == "Closed":
        execute(
            "UPDATE escalations SET status='Resolved', resolved_at=? WHERE complaint_id=?",
            (now_iso(), complaint_id),
        )


def analytics():
    return {
        "status": query_all("SELECT status label, COUNT(*) value FROM complaints GROUP BY status"),
        "priority": query_all("SELECT ai_priority label, COUNT(*) value FROM complaints GROUP BY ai_priority"),
        "category": query_all("SELECT category label, COUNT(*) value FROM complaints GROUP BY category"),
        "totals": query_one(
            """
            SELECT
              COUNT(*) total,
              SUM(CASE WHEN status='Escalated' THEN 1 ELSE 0 END) escalated,
              SUM(CASE WHEN status='Closed' THEN 1 ELSE 0 END) closed
            FROM complaints
            """
        ),
    }

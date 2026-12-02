"""SQLite persistence for CIVORA."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from config import DB_PATH


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user','moderator')),
                language TEXT NOT NULL DEFAULT 'English',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                category TEXT NOT NULL,
                location_type TEXT NOT NULL,
                location TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL,
                summary TEXT NOT NULL DEFAULT '',
                potential_duplicate INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Submitted',
                photo BLOB,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS report_status_history (
                id INTEGER PRIMARY KEY,
                report_id INTEGER NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
                status TEXT NOT NULL,
                changed_by INTEGER REFERENCES users(id),
                changed_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS scenarios (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                prompt TEXT NOT NULL,
                choices TEXT NOT NULL,
                answer_index INTEGER NOT NULL,
                explanation TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS user_scores (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                scenario_id INTEGER NOT NULL REFERENCES scenarios(id),
                points INTEGER NOT NULL,
                correct INTEGER NOT NULL,
                completed_at TEXT NOT NULL,
                UNIQUE(user_id, scenario_id)
            );
            CREATE TABLE IF NOT EXISTS achievements (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                badge_key TEXT NOT NULL,
                earned_at TEXT NOT NULL,
                UNIQUE(user_id, badge_key)
            );
            CREATE TABLE IF NOT EXISTS activity_history (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                activity_type TEXT NOT NULL,
                detail TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_reports_created ON reports(created_at);
            CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status);
            CREATE INDEX IF NOT EXISTS idx_reports_user ON reports(user_id);
            CREATE INDEX IF NOT EXISTS idx_activity_user ON activity_history(user_id, created_at);
            """
        )
        report_columns = {row["name"] for row in conn.execute("PRAGMA table_info(reports)")}
        if "ai_category" not in report_columns:
            conn.execute("ALTER TABLE reports ADD COLUMN ai_category TEXT")
        if "potential_duplicate" not in report_columns:
            conn.execute("ALTER TABLE reports ADD COLUMN potential_duplicate INTEGER NOT NULL DEFAULT 0")
        seed_scenarios(conn)


def seed_scenarios(conn: sqlite3.Connection) -> None:
    items = [
        ("A seat for someone who needs it", "Priority seating", "Beginner",
         "You are sitting in a priority seat and notice an older passenger standing nearby. What is the most considerate response?",
         ["Offer the seat politely", "Wait for someone else to act", "Pretend not to notice", "Tell them to find another seat"], 0,
         "Priority seating is intended for people who may need it more. Offer the seat respectfully without making assumptions or creating pressure."),
        ("The crowded doorway", "Metro etiquette", "Beginner",
         "Passengers are trying to exit a train while people wait directly in front of the doors. What should you do?",
         ["Stand to the side and let passengers exit first", "Push in quickly", "Hold the doors open", "Film the crowd"], 0,
         "Keeping doorways clear helps everyone board and exit safely. Step aside and wait until passengers have left."),
        ("A queue moves slowly", "Queue discipline", "Intermediate",
         "You are in a long queue and someone appears to have joined ahead of you. What is a constructive first step?",
         ["Calmly ask whether they are joining the queue", "Shout at them", "Block them physically", "Post their photo online"], 0,
         "A calm, non-confrontational question can resolve misunderstandings. If it feels unsafe, seek help from staff instead."),
        ("A snack wrapper", "Public cleanliness", "Beginner",
         "There is no bin immediately beside you after you finish a snack in a park. What is the responsible choice?",
         ["Keep the wrapper until you find a bin", "Leave it under a bench", "Put it in a planter", "Ask another visitor to take it"], 0,
         "Carry small waste until you can dispose of it properly. Shared spaces stay welcoming when everyone does their part."),
        ("A blocked footpath", "Road behaviour", "Intermediate",
         "A group has stopped across a narrow footpath while taking photos. What is a considerate action?",
         ["Politely ask them to leave a clear path", "Push through the group", "Photograph and shame them", "Step into moving traffic"], 0,
         "A polite request can help restore access. Avoid escalation and do not put yourself in danger."),
        ("A confusing public sign", "Shared facilities", "Beginner",
         "A sign's instruction is unclear to you. What is the safest next step?",
         ["Look for an official source or ask staff", "Assume it does not apply", "Ignore all nearby signs", "Tell others a rule you are unsure about"], 0,
         "When a rule is unclear, check with staff or the relevant authority. CIVORA gives general guidance, not a substitute for official notices."),
    ]
    for title, category, difficulty, prompt, choices, answer_index, explanation in items:
        conn.execute(
            """INSERT INTO scenarios
               (title,category,difficulty,prompt,choices,answer_index,explanation)
               SELECT ?,?,?,?,?,?,?
               WHERE NOT EXISTS (
                   SELECT 1 FROM scenarios WHERE title=? AND category=?
               )""",
            (title, category, difficulty, prompt, json.dumps(choices), answer_index,
             explanation, title, category),
        )


def create_user(name: str, email: str, password_hash: str, salt: str, role: str = "user") -> int:
    with connection() as conn:
        cur = conn.execute(
            "INSERT INTO users (name,email,password_hash,password_salt,role,created_at) VALUES (?,?,?,?,?,?)",
            (name, email.strip().lower(), password_hash, salt, role, _now()),
        )
        return int(cur.lastrowid)


def user_by_email(email: str):
    with connection() as conn:
        return conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()


def update_language(user_id: int, language: str) -> None:
    with connection() as conn:
        conn.execute("UPDATE users SET language=? WHERE id=?", (language, user_id))


def add_activity(user_id: int, activity_type: str, detail: str) -> None:
    with connection() as conn:
        conn.execute(
            "INSERT INTO activity_history (user_id,activity_type,detail,created_at) VALUES (?,?,?,?)",
            (user_id, activity_type, detail[:300], _now()),
        )


def list_activity(user_id: int, limit: int = 20):
    with connection() as conn:
        return conn.execute(
            "SELECT * FROM activity_history WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()

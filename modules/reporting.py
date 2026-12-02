"""Civic report validation, storage, and moderation queries."""

from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher

from config import ISSUE_CATEGORIES, LOCATION_TYPES, REPORT_STATUSES
from modules.ai_engine import classify_report, suggest_report_category
from modules.database import connection
from modules.scanner import validate_image


def submit_report(
    user_id: int,
    category: str,
    location_type: str,
    description: str,
    location: str = "",
    photo: bytes | None = None,
    language: str = "English",
):
    description = description.strip()
    location = location.strip()
    if category not in ISSUE_CATEGORIES:
        raise ValueError("Choose a valid issue category.")
    if location_type not in LOCATION_TYPES:
        raise ValueError("Choose a valid location type.")
    if not 15 <= len(description) <= 2000:
        raise ValueError("Describe the issue in 15 to 2,000 characters.")
    if len(location) > 160:
        raise ValueError("Location must be 160 characters or fewer.")
    if photo is not None and len(photo) > 5 * 1024 * 1024:
        raise ValueError("The optional photo must be 5 MB or smaller.")
    if photo is not None:
        validate_image(photo)

    summary, _source = classify_report(description, language)
    ai_category, _category_source = suggest_report_category(description, ISSUE_CATEGORIES)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connection() as conn:
        recent = conn.execute(
            """SELECT description FROM reports
               WHERE category=? AND location_type=? AND created_at >= ?
               ORDER BY created_at DESC LIMIT 250""",
            (
                category,
                location_type,
                (datetime.now(timezone.utc) - timedelta(days=30)).isoformat(timespec="seconds"),
            ),
        ).fetchall()
        normalized = " ".join(description.casefold().split())
        potential_duplicate = any(
            SequenceMatcher(None, normalized, " ".join(row["description"].casefold().split())).ratio() >= 0.82
            for row in recent
        )
        cursor = conn.execute(
            """INSERT INTO reports
               (user_id,category,ai_category,location_type,location,description,summary,
                potential_duplicate,photo,created_at,updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
            (
                user_id, category, ai_category, location_type, location, description,
                summary, int(potential_duplicate), photo, now, now,
            ),
        )
        report_id = int(cursor.lastrowid)
        conn.execute(
            "INSERT INTO report_status_history (report_id,status,changed_by,changed_at) VALUES (?,?,?,?)",
            (report_id, "Submitted", user_id, now),
        )
        conn.execute(
            "INSERT INTO activity_history (user_id,activity_type,detail,created_at) VALUES (?,?,?,?)",
            (user_id, "Report submitted", f"Report #{report_id}: {category}", now),
        )
    return report_id


def list_reports(user_id: int | None = None, status: str | None = None, query: str = ""):
    sql = """SELECT r.id,r.user_id,r.category,r.ai_category,r.location_type,r.location,r.description,
                    r.summary,r.potential_duplicate,r.status,r.created_at,r.updated_at,u.name,u.email
             FROM reports r JOIN users u ON u.id=r.user_id WHERE 1=1"""
    params: list = []
    if user_id is not None:
        sql += " AND r.user_id=?"
        params.append(user_id)
    if status and status in REPORT_STATUSES:
        sql += " AND r.status=?"
        params.append(status)
    if query.strip():
        term = f"%{query.strip()[:100]}%"
        sql += " AND (r.category LIKE ? OR r.location_type LIKE ? OR r.location LIKE ? OR r.description LIKE ? OR CAST(r.id AS TEXT) LIKE ?)"
        params.extend([term] * 5)
    sql += " ORDER BY r.created_at DESC,r.id DESC"
    with connection() as conn:
        return conn.execute(sql, params).fetchall()


def report_photo(report_id: int):
    with connection() as conn:
        row = conn.execute("SELECT photo FROM reports WHERE id=?", (report_id,)).fetchone()
        return row["photo"] if row else None


def update_report_status(report_id: int, status: str, moderator_id: int) -> None:
    if status not in REPORT_STATUSES:
        raise ValueError("Choose a valid report status.")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with connection() as conn:
        exists = conn.execute("SELECT user_id FROM reports WHERE id=?", (report_id,)).fetchone()
        if exists is None:
            raise ValueError("Report no longer exists.")
        conn.execute("UPDATE reports SET status=?,updated_at=? WHERE id=?", (status, now, report_id))
        conn.execute(
            "INSERT INTO report_status_history (report_id,status,changed_by,changed_at) VALUES (?,?,?,?)",
            (report_id, status, moderator_id, now),
        )
        conn.execute(
            "INSERT INTO activity_history (user_id,activity_type,detail,created_at) VALUES (?,?,?,?)",
            (moderator_id, "Report status updated", f"Report #{report_id} set to {status}", now),
        )


def report_history(report_id: int):
    with connection() as conn:
        return conn.execute(
            """SELECT h.status,h.changed_at,u.name FROM report_status_history h
               LEFT JOIN users u ON u.id=h.changed_by WHERE h.report_id=? ORDER BY h.changed_at""",
            (report_id,),
        ).fetchall()

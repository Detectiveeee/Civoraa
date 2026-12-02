"""Civic learning scenario progression."""

import json
from datetime import date

from config import SCENARIO_CATEGORIES
from modules.database import connection


def save_generated_scenario(data: dict):
    required = {"title", "category", "difficulty", "prompt", "choices", "answer_index", "explanation"}
    if not isinstance(data, dict) or not required.issubset(data):
        raise ValueError("The generated challenge did not match the expected format.")
    if data["category"] not in SCENARIO_CATEGORIES:
        raise ValueError("The generated challenge used an unsupported topic.")
    if data["difficulty"] not in {"Beginner", "Intermediate", "Advanced"}:
        raise ValueError("The generated challenge used an unsupported difficulty.")
    if not isinstance(data["choices"], list) or len(data["choices"]) != 4:
        raise ValueError("The generated challenge must have four choices.")
    if any(not isinstance(choice, str) or not choice.strip() or len(choice) > 240 for choice in data["choices"]):
        raise ValueError("The generated challenge contains an invalid choice.")
    if type(data["answer_index"]) is not int or data["answer_index"] not in range(4):
        raise ValueError("The generated challenge has an invalid answer.")
    for key, limit in (("title", 100), ("prompt", 600), ("explanation", 600)):
        if not isinstance(data[key], str) or not data[key].strip() or len(data[key]) > limit:
            raise ValueError("The generated challenge contains invalid text.")
    with connection() as conn:
        cursor = conn.execute(
            """INSERT INTO scenarios (title,category,difficulty,prompt,choices,answer_index,explanation)
               VALUES (?,?,?,?,?,?,?)""",
            (
                data["title"].strip(), data["category"], data["difficulty"],
                data["prompt"].strip(), json.dumps([choice.strip() for choice in data["choices"]]),
                data["answer_index"], data["explanation"].strip(),
            ),
        )
        return int(cursor.lastrowid)


def get_scenarios(category: str | None = None, difficulty: str | None = None):
    sql = "SELECT * FROM scenarios WHERE 1=1"
    params = []
    if category:
        sql += " AND category=?"
        params.append(category)
    if difficulty:
        sql += " AND difficulty=?"
        params.append(difficulty)
    sql += " ORDER BY id"
    with connection() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [
            {**dict(row), "choices": json.loads(row["choices"])}
            for row in rows
        ]


def daily_scenario_id() -> int | None:
    rows = get_scenarios()
    if not rows:
        return None
    return rows[date.today().toordinal() % len(rows)]["id"]


def record_answer(user_id: int, scenario_id: int, selected_index: int):
    with connection() as conn:
        row = conn.execute("SELECT * FROM scenarios WHERE id=?", (scenario_id,)).fetchone()
        if row is None:
            raise ValueError("This scenario is no longer available.")
        previous = conn.execute(
            "SELECT 1 FROM user_scores WHERE user_id=? AND scenario_id=?",
            (user_id, scenario_id),
        ).fetchone()
        if previous:
            return {
                "correct": selected_index == row["answer_index"],
                "points": 0,
                "already_completed": True,
                "answer_index": row["answer_index"],
                "explanation": row["explanation"],
                "choices": json.loads(row["choices"]),
            }
        correct = selected_index == row["answer_index"]
        points = 10 if correct else 3
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        conn.execute(
            "INSERT INTO user_scores (user_id,scenario_id,points,correct,completed_at) VALUES (?,?,?,?,?)",
            (user_id, scenario_id, points, int(correct), now),
        )
        conn.execute(
            "INSERT INTO activity_history (user_id,activity_type,detail,created_at) VALUES (?,?,?,?)",
            (user_id, "Scenario completed", f"{row['title']} · +{points} learning points", now),
        )
        count = conn.execute("SELECT COUNT(*) FROM user_scores WHERE user_id=?", (user_id,)).fetchone()[0]
        badges = []
        if count >= 1:
            badges.append("first-step")
        if count >= 5:
            badges.append("curious-citizen")
        if count >= 10:
            badges.append("civic-champion")
        for badge in badges:
            conn.execute(
                "INSERT OR IGNORE INTO achievements (user_id,badge_key,earned_at) VALUES (?,?,?)",
                (user_id, badge, now),
            )
        return {
            "correct": correct,
            "points": points,
            "already_completed": False,
            "answer_index": row["answer_index"],
            "explanation": row["explanation"],
            "choices": json.loads(row["choices"]),
        }


def user_progress(user_id: int):
    with connection() as conn:
        score = conn.execute(
            "SELECT COALESCE(SUM(points),0) points,COUNT(*) completed,SUM(correct) correct FROM user_scores WHERE user_id=?",
            (user_id,),
        ).fetchone()
        achievements = conn.execute(
            "SELECT badge_key,earned_at FROM achievements WHERE user_id=? ORDER BY earned_at",
            (user_id,),
        ).fetchall()
        return dict(score), achievements

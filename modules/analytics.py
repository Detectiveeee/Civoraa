"""Report analytics data access and cautious insight generation."""

import pandas as pd

from modules.database import connection


def report_dataframe():
    with connection() as conn:
        return pd.read_sql_query(
            """SELECT category,location_type,status,created_at
               FROM reports ORDER BY created_at""",
            conn,
        )


def user_metrics(user_id: int):
    with connection() as conn:
        reports = conn.execute("SELECT COUNT(*) FROM reports WHERE user_id=?", (user_id,)).fetchone()[0]
        recent = conn.execute(
            """SELECT category,status,location_type,created_at FROM reports
               WHERE user_id=? ORDER BY created_at DESC LIMIT 5""",
            (user_id,),
        ).fetchall()
        return {"reports": reports, "recent": recent}

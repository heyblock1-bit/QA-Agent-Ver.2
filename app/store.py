import os
import sqlite3
from datetime import datetime
from app.timeutils import KST


def _now():
    return datetime.now(KST).isoformat()


class Store:
    def __init__(self, db_path):
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.db_path = db_path
        self._init_tables()

    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_tables(self):
        with self._conn() as c:
            c.execute(
                """CREATE TABLE IF NOT EXISTS results (
                    feature TEXT NOT NULL, tc_id TEXT NOT NULL, platform TEXT NOT NULL,
                    result TEXT NOT NULL, updated_at TEXT NOT NULL,
                    PRIMARY KEY (feature, tc_id, platform))"""
            )
            c.execute(
                """CREATE TABLE IF NOT EXISTS tickets (
                    jira_key TEXT PRIMARY KEY, feature TEXT NOT NULL, tc_id TEXT NOT NULL,
                    platform TEXT NOT NULL, url TEXT NOT NULL, status TEXT,
                    created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"""
            )

    def set_result(self, feature, tc_id, platform, result):
        with self._conn() as c:
            c.execute(
                """INSERT INTO results (feature, tc_id, platform, result, updated_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(feature, tc_id, platform)
                   DO UPDATE SET result=excluded.result, updated_at=excluded.updated_at""",
                (feature, tc_id, platform, result, _now()),
            )

    def get_results(self, feature):
        with self._conn() as c:
            rows = c.execute(
                "SELECT tc_id, platform, result FROM results WHERE feature=?", (feature,)
            ).fetchall()
        return {(r["tc_id"], r["platform"]): r["result"] for r in rows}

    def add_ticket(self, feature, tc_id, platform, jira_key, url, status):
        now = _now()
        with self._conn() as c:
            c.execute(
                """INSERT OR REPLACE INTO tickets
                   (jira_key, feature, tc_id, platform, url, status, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (jira_key, feature, tc_id, platform, url, status, now, now),
            )

    def get_tickets(self, feature):
        with self._conn() as c:
            rows = c.execute(
                "SELECT jira_key, tc_id, platform, url, status FROM tickets WHERE feature=?",
                (feature,),
            ).fetchall()
        return [dict(r) for r in rows]

    def all_tickets(self):
        with self._conn() as c:
            rows = c.execute(
                "SELECT jira_key, feature, tc_id, platform, url, status FROM tickets"
            ).fetchall()
        return [dict(r) for r in rows]

    def update_ticket_status(self, jira_key, status):
        with self._conn() as c:
            c.execute(
                "UPDATE tickets SET status=?, updated_at=? WHERE jira_key=?",
                (status, _now(), jira_key),
            )

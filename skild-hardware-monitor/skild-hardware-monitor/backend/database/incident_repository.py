
from database.connection import get_connection


def initialize_database():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                device_name TEXT NOT NULL,
                message TEXT NOT NULL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                resolved_at TEXT,
                duration_seconds REAL
            )
        """)

        conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
            idx_unique_open_incident
            ON incidents(device_id, message)
            WHERE status = 'open'
        """)


def create_incident(device_id, device_name, message, severity, timestamp):

    with get_connection() as conn:

        cursor = conn.execute("""
            INSERT OR IGNORE INTO incidents (
                device_id, device_name, message,
                severity, status, timestamp
            )
            VALUES (?, ?, ?, ?, 'open', ?)
        """, (device_id, device_name, message, severity, timestamp))

        return cursor.rowcount == 1


def get_open_incidents(device_id=None):

    with get_connection() as conn:

        if device_id:
            rows = conn.execute("""
                SELECT * FROM incidents
                WHERE device_id = ? AND status = 'open'
            """, (device_id,)).fetchall()

        else:
            rows = conn.execute("""
                SELECT * FROM incidents
                WHERE status = 'open'
            """).fetchall()

        return [dict(row) for row in rows]


def resolve_incident(device_id, message, resolved_at, duration_seconds):

    with get_connection() as conn:

        conn.execute("""
            UPDATE incidents
            SET status = 'resolved',
                resolved_at = ?,
                duration_seconds = ?
            WHERE device_id = ?
              AND message = ?
              AND status = 'open'
        """, (resolved_at, duration_seconds, device_id, message))


def get_device_failure_stats():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT
                device_id,
                device_name,
                COUNT(*) AS failure_count,
                MAX(timestamp) AS last_failure
            FROM incidents
            GROUP BY device_id, device_name
            ORDER BY failure_count DESC
        """).fetchall()

        return [dict(row) for row in rows]
    
def get_all_incidents():

    with get_connection() as conn:

        rows = conn.execute("""
            SELECT * FROM incidents
            ORDER BY id DESC
        """).fetchall()

        return [dict(row) for row in rows]
    



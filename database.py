import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "campuspulse.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id TEXT UNIQUE NOT NULL,
                student_name TEXT NOT NULL,
                category TEXT NOT NULL,
                location TEXT NOT NULL,
                description TEXT NOT NULL,
                severity INTEGER NOT NULL,
                affected_people INTEGER NOT NULL,
                priority_score INTEGER NOT NULL,
                priority TEXT NOT NULL,
                department TEXT NOT NULL,
                status TEXT DEFAULT 'Pending',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                resolved_at TEXT
            )
        """)

        existing_columns = {
            row["name"]
            for row in cursor.execute(
                "PRAGMA table_info(complaints)"
            ).fetchall()
        }

        new_columns = {
            "building": "TEXT",
            "email": "TEXT",
            "image_path": "TEXT",
            "feedback": "TEXT"
        }

        for column, data_type in new_columns.items():
            if column not in existing_columns:
                cursor.execute(
                    f"ALTER TABLE complaints ADD COLUMN {column} {data_type}"
                )

        connection.commit()
        print("CampusPulse database initialized successfully!")

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
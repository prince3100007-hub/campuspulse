
from datetime import datetime
import uuid
import re

from database import get_connection, initialize_database
from priority_engine import (
    calculate_priority,
    assign_department,
    ALLOWED_CATEGORIES
)


def register_complaint(
    student_name,
    category,
    location,
    description,
    severity,
    affected_people,
    building="",
    email="",
    image_path=None,
    feedback=""
):
    """Register a new campus complaint."""

    student_name = student_name.strip()
    category = category.strip()
    location = location.strip()
    description = description.strip()
    building = building.strip()
    email = email.strip()
    feedback = feedback.strip()

    if not student_name:
        raise ValueError("Student name is required.")

    if category not in ALLOWED_CATEGORIES:
        raise ValueError("Please select a valid complaint category.")

    if not location or not building:
        raise ValueError("Building and location are required.")

    if len(description) < 5:
        raise ValueError("Description must contain at least 5 characters.")

    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Please enter a valid email address.")

    priority_score, priority = calculate_priority(
        category,
        severity,
        affected_people
    )

    department = assign_department(category)

    complaint_id = "CP-" + uuid.uuid4().hex[:8].upper()

    current_time = datetime.now().isoformat(timespec="seconds")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO complaints (
                complaint_id,
                student_name,
                category,
                location,
                description,
                severity,
                affected_people,
                priority_score,
                priority,
                department,
                status,
                created_at,
                updated_at,
                building,
                email,
                image_path,
                feedback
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                complaint_id,
                student_name,
                category,
                location,
                description,
                severity,
                affected_people,
                priority_score,
                priority,
                department,
                "Pending",
                current_time,
                current_time,
                building,
                email,
                image_path,
                feedback
            )
        )

        connection.commit()

        return complaint_id, priority, department

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_all_complaints(include_sensitive=False):
    """
    Fetch complaints.

    Ragging complaints are excluded by default.
    Authenticated admin routes can explicitly include them.
    """

    connection = get_connection()

    try:
        cursor = connection.cursor()

        if include_sensitive:
            cursor.execute(
                """
                SELECT * FROM complaints
                ORDER BY created_at DESC
                """
            )
        else:
            cursor.execute(
                """
                SELECT * FROM complaints
                WHERE category != 'Ragging'
                ORDER BY created_at DESC
                """
            )

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def update_complaint_status(complaint_id, new_status):
    """Update complaint status."""

    allowed_statuses = {
        "Pending",
        "In Progress",
        "Resolved"
    }

    if new_status not in allowed_statuses:
        raise ValueError("Invalid complaint status.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        current_time = datetime.now().isoformat(timespec="seconds")

        resolved_at = (
            current_time if new_status == "Resolved" else None
        )

        cursor.execute(
            """
            UPDATE complaints
            SET status = ?,
                updated_at = ?,
                resolved_at = ?
            WHERE complaint_id = ?
            """,
            (
                new_status,
                current_time,
                resolved_at,
                complaint_id
            )
        )

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
    print("CampusPulse Complaint Manager is ready!")

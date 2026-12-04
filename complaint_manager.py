from datetime import datetime
import uuid

from database import get_connection, initialize_database
from priority_engine import calculate_priority, assign_department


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
    """Validate and save a new campus complaint."""

    student_name = student_name.strip()
    category = category.strip()
    location = location.strip()
    description = description.strip()
    building = building.strip()
    email = email.strip()
    feedback = feedback.strip()

    if not all([
        student_name,
        category,
        location,
        description,
        building
    ]):
        raise ValueError(
            "Student name, category, building, location "
            "and description are required."
        )

    if len(description) < 5:
        raise ValueError(
            "Description must contain at least 5 characters."
        )

    if email and (
        "@" not in email or "." not in email.split("@")[-1]
    ):
        raise ValueError(
            "Please enter a valid email address or leave it blank."
        )

    score, priority = calculate_priority(
        category,
        int(severity),
        int(affected_people)
    )

    department = assign_department(category)

    complaint_id = "CP-" + uuid.uuid4().hex[:8].upper()

    current_time = datetime.now().isoformat(
        timespec="seconds"
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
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
        """, (
            complaint_id,
            student_name,
            category,
            location,
            description,
            int(severity),
            int(affected_people),
            score,
            priority,
            department,
            "Pending",
            current_time,
            current_time,
            building,
            email or None,
            image_path or None,
            feedback or None
        ))

        connection.commit()

    finally:
        connection.close()

    return complaint_id, priority, department


def get_all_complaints():
    """Retrieve all complaints, newest first."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM complaints
            ORDER BY created_at DESC, id DESC
        """)

        complaints = cursor.fetchall()

        return [dict(row) for row in complaints]

    finally:
        connection.close()


def update_complaint_status(
    complaint_id,
    new_status
):
    """Update complaint status."""

    allowed_statuses = {
        "Pending",
        "In Progress",
        "Resolved"
    }

    if new_status not in allowed_statuses:
        raise ValueError("Invalid complaint status.")

    current_time = datetime.now().isoformat(
        timespec="seconds"
    )

    resolved_at = (
        current_time
        if new_status == "Resolved"
        else None
    )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE complaints
            SET
                status = ?,
                updated_at = ?,
                resolved_at = ?
            WHERE complaint_id = ?
        """, (
            new_status,
            current_time,
            resolved_at,
            complaint_id
        ))

        updated = cursor.rowcount > 0

        connection.commit()

        return updated

    finally:
        connection.close()


if __name__ == "__main__":

    initialize_database()

    complaints = get_all_complaints()

    print("CampusPulse Complaint Manager")
    print("Total complaints:", len(complaints))

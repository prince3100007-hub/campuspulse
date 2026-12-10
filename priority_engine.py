
# CampusPulse - Updated Priority Engine

# Approved complaint categories and department mapping
DEPARTMENTS = {
    "Wi-Fi": "IT Department",
    "Electrical": "Electrical Maintenance",
    "Classroom": "Facility Management",
    "Ragging": "Student Welfare / Anti-Ragging Committee",
    "Cleanliness": "Housekeeping Department",
    "Water": "Water and Sanitation Department",
    "Safety": "Campus Security Department"
}

# Categories requiring special priority attention
SAFETY_CATEGORIES = {
    "Electrical",
    "Ragging",
    "Safety"
}

ALLOWED_CATEGORIES = set(DEPARTMENTS.keys())


def validate_inputs(category, severity, affected_people):
    """Validate complaint category and priority inputs."""

    if category not in ALLOWED_CATEGORIES:
        raise ValueError("Invalid complaint category.")

    if not isinstance(severity, int) or not 1 <= severity <= 5:
        raise ValueError("Severity must be between 1 and 5.")

    if not isinstance(affected_people, int) or affected_people < 1:
        raise ValueError("Affected people must be at least 1.")


def calculate_priority(category, severity, affected_people):
    """Calculate complaint priority."""

    validate_inputs(category, severity, affected_people)

    # Cap impact contribution at 5
    impact_score = min(affected_people, 5)

    # Additional score for sensitive or safety-related issues
    safety_score = 5 if category in SAFETY_CATEGORIES else 3

    priority_score = severity + impact_score + safety_score

    # Special priority escalation
    if category in SAFETY_CATEGORIES:
        priority = "Critical"

    elif priority_score >= 12:
        priority = "Critical"

    elif priority_score >= 9:
        priority = "High"

    elif priority_score >= 6:
        priority = "Medium"

    else:
        priority = "Low"

    return priority_score, priority


def assign_department(category):
    """Assign complaint to the appropriate department."""

    if category not in ALLOWED_CATEGORIES:
        raise ValueError("Invalid complaint category.")

    return DEPARTMENTS[category]


if __name__ == "__main__":

    score, priority = calculate_priority(
        "Wi-Fi", 4, 5
    )

    department = assign_department("Wi-Fi")

    print("CampusPulse Priority Engine")
    print("---------------------------")
    print("Priority Score:", score)
    print("Priority Level:", priority)
    print("Assigned Department:", department)

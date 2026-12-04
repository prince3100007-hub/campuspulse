# CampusPulse - Priority Engine

# Department mapping
DEPARTMENTS = {
    "Wi-Fi": "IT Department",
    "Electrical": "Electrical Maintenance",
    "Plumbing": "Plumbing Department",
    "Classroom": "Facility Management",
    "Laboratory": "Lab Maintenance",
    "Cleanliness": "Housekeeping",
    "Other": "General Administration"
}

# Safety-related categories
SAFETY_CATEGORIES = {
    "Electrical",
    "Fire",
    "Structural Hazard"
}


def validate_inputs(severity, affected_people):
    """Validate complaint inputs."""

    if not isinstance(severity, int) or not 1 <= severity <= 5:
        raise ValueError("Severity must be between 1 and 5.")

    if not isinstance(affected_people, int) or not 1 <= affected_people <= 5:
        raise ValueError("Affected people score must be between 1 and 5.")


def calculate_priority(category, severity, affected_people):
    """Calculate complaint priority."""

    validate_inputs(severity, affected_people)

    # Additional impact score
    impact_score = 5 if category in SAFETY_CATEGORIES else 3

    priority_score = severity + affected_people + impact_score

    # Mandatory safety escalation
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
    """Assign complaint to the relevant department."""

    return DEPARTMENTS.get(
        category,
        "General Administration"
    )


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

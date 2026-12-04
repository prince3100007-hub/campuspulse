from collections import Counter


def get_analytics_summary(complaints):
    """Calculate overall complaint statistics."""

    total = len(complaints)

    status_counts = Counter()
    priority_counts = Counter()
    building_counts = Counter()
    category_counts = Counter()

    for complaint in complaints:

        status = complaint.get("status") or "Pending"
        priority = complaint.get("priority") or "Unknown"
        building = complaint.get("building") or "Not Specified"
        category = complaint.get("category") or "Other"

        status_counts[status] += 1
        priority_counts[priority] += 1
        building_counts[building] += 1
        category_counts[category] += 1

    resolved = status_counts.get("Resolved", 0)
    pending = status_counts.get("Pending", 0)
    in_progress = status_counts.get("In Progress", 0)

    resolution_rate = (
        round((resolved / total) * 100, 1)
        if total > 0
        else 0
    )

    return {
        "total": total,
        "pending": pending,
        "in_progress": in_progress,
        "resolved": resolved,
        "resolution_rate": resolution_rate,
        "status_counts": dict(status_counts),
        "priority_counts": dict(priority_counts),
        "building_counts": dict(building_counts),
        "category_counts": dict(category_counts)
    }


def get_building_statistics(complaints):
    """Return complaint counts for each building."""

    counts = Counter()

    for complaint in complaints:
        building = complaint.get("building") or "Not Specified"
        counts[building] += 1

    return dict(counts)


def get_category_statistics(complaints):
    """Return complaint counts for each category."""

    counts = Counter()

    for complaint in complaints:
        category = complaint.get("category") or "Other"
        counts[category] += 1

    return dict(counts)


def get_priority_statistics(complaints):
    """Return complaint counts for each priority."""

    counts = Counter()

    for complaint in complaints:
        priority = complaint.get("priority") or "Unknown"
        counts[priority] += 1

    return dict(counts)


def get_status_statistics(complaints):
    """Return complaint counts for each status."""

    counts = Counter()

    for complaint in complaints:
        status = complaint.get("status") or "Pending"
        counts[status] += 1

    return dict(counts)

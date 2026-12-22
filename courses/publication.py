"""Contrato de destinatarios, compatible con preparaciones anteriores."""
from uuid import UUID


def valid_targets(config):
    base = {"student_ids", "cover_name", "cover_sha256"}
    extra = {"course_ids", "course_revisions"}
    if set(config) not in (base, base | extra):
        return False
    ids = config.get("student_ids")
    courses, revisions = config.get("course_ids", []), config.get("course_revisions", {})
    if not isinstance(ids, list) or any(type(i) is not int or i <= 0 for i in ids) or len(set(ids)) != len(ids):
        return False
    if not isinstance(courses, list) or not isinstance(revisions, dict):
        return False
    try:
        if any(not isinstance(i, str) or str(UUID(i)) != i for i in courses) or len(set(courses)) != len(courses):
            return False
    except (ValueError, TypeError, AttributeError):
        return False
    return bool(ids or courses) and set(revisions) == set(courses) and all(type(v) is int and v >= 1 for v in revisions.values())

"""Role-Based Access Control (RBAC) definitions for CampusSeal."""

from enum import StrEnum


class UserRole(StrEnum):
    """University portal roles enforced server-side on protected endpoints."""

    ADMIN = "admin"
    FACULTY = "faculty"
    STUDENT = "student"


# Planned permission matrix (to be enforced once authentication is implemented):
# - ADMIN: manage users, rotate signing keys, inspect audit logs, revoke circulars.
# - FACULTY: upload, digitally sign, and publish academic circulars.
# - STUDENT: view published circulars and verify uploaded PDF documents.
ROLE_PERMISSIONS: dict[UserRole, tuple[str, ...]] = {
    UserRole.ADMIN: (
        "users:manage",
        "keys:manage",
        "audit:read",
        "circulars:publish",
        "circulars:revoke",
        "circulars:verify",
    ),
    UserRole.FACULTY: (
        "circulars:publish",
        "circulars:read",
        "circulars:verify",
    ),
    UserRole.STUDENT: (
        "circulars:read",
        "circulars:verify",
    ),
}

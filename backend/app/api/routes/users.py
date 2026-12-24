"""Admin user and department management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.routes.auth import serialize_user
from app.core.auth import get_current_user, require_roles
from app.core.rbac import UserRole
from app.core.security import hash_password
from app.db.session import get_db
from app.models.department import Department
from app.models.user import User
from app.schemas import DepartmentCreate, DepartmentOut, UserCreate, UserOut, UserUpdate
from app.services.audit import log_audit_event

router = APIRouter(tags=["users & departments"])


@router.get("/departments", response_model=list[DepartmentOut], summary="List departments")
def list_departments(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
) -> list[Department]:
    """Return all academic departments for filters and forms."""
    return list(db.scalars(select(Department).order_by(Department.name)).all())


@router.post(
    "/departments",
    response_model=DepartmentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create department (Admin only)",
)
def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> Department:
    """Create a new academic department."""
    code = payload.code.strip().upper()
    name = payload.name.strip()
    existing = db.scalar(
        select(Department).where((Department.code == code) | (Department.name == name))
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A department with this name or code already exists.",
        )

    dept = Department(name=name, code=code)
    db.add(dept)
    db.flush()
    log_audit_event(
        db,
        actor=admin,
        action="department.create",
        target_type="department",
        target_id=dept.id,
        details=f"Created department {dept.name} ({dept.code}).",
    )
    db.commit()
    db.refresh(dept)
    return dept


@router.get("/users", response_model=list[UserOut], summary="List all users (Admin only)")
def list_users(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[UserOut]:
    """Return all registered portal accounts."""
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    return [serialize_user(user) for user in users]


@router.post(
    "/users",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create faculty, student, or admin account (Admin only)",
)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> UserOut:
    """Only administrators can create accounts or grant publishing permissions."""
    email = payload.email.strip().lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    if payload.department_id is not None:
        dept = db.scalar(select(Department).where(Department.id == payload.department_id))
        if not dept:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Department not found.",
            )

    can_publish = payload.can_publish if payload.role in (UserRole.FACULTY, UserRole.ADMIN) else False
    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        department_id=payload.department_id,
        can_publish=can_publish,
        is_active=True,
    )
    db.add(user)
    db.flush()
    log_audit_event(
        db,
        actor=admin,
        action="user.create",
        target_type="user",
        target_id=user.id,
        details=f"Created {user.role.value} account {user.email} (can_publish={user.can_publish}).",
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@router.patch(
    "/users/{user_id}",
    response_model=UserOut,
    summary="Update user permissions or status (Admin only)",
)
def update_user(
    user_id: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> UserOut:
    """Update department assignment, publishing permission, or active state."""
    user = db.scalar(select(User).where(User.id == user_id))
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.department_id is not None:
        dept = db.scalar(select(Department).where(Department.id == payload.department_id))
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
        user.department_id = dept.id
    if payload.can_publish is not None:
        if user.role == UserRole.STUDENT and payload.can_publish:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Student accounts cannot be granted circular publishing permissions.",
            )
        user.can_publish = payload.can_publish
    if payload.is_active is not None:
        if user.id == admin.id and not payload.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You cannot deactivate your own admin account.",
            )
        user.is_active = payload.is_active

    log_audit_event(
        db,
        actor=admin,
        action="user.update",
        target_type="user",
        target_id=user.id,
        details=f"Updated {user.email} (can_publish={user.can_publish}, active={user.is_active}).",
    )
    db.commit()
    db.refresh(user)
    return serialize_user(user)

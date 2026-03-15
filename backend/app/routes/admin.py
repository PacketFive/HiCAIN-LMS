"""
Admin REST API routes – user management and course management.

All endpoints require a valid JWT with role = 'admin'.
Access via: /api/v1/admin/...

Use FastAPI's interactive docs at /docs to test these endpoints.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.models import Course, Enrollment, User, UserRole
from app.services.auth import require_admin

router = APIRouter(prefix="/admin", tags=["admin"])

AdminUser = Annotated[User, Depends(require_admin)]
DB = Annotated[AsyncSession, Depends(get_db)]


# ── Response schemas ──────────────────────────────────────────────────────────


class UserAdminView(BaseModel):
    id: str
    username: str
    email: str
    role: str
    is_active: bool
    email_verified: bool
    created_at: str

    model_config = {"from_attributes": True}


class CourseAdminView(BaseModel):
    id: str
    title: str
    slug: str
    level: str
    is_published: bool
    instructor_id: str
    created_at: str

    model_config = {"from_attributes": True}


class UpdateUserRequest(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None
    email_verified: bool | None = None


class UpdateCourseRequest(BaseModel):
    is_published: bool | None = None


# ── User management ────────────────────────────────────────────────────────────


@router.get("/users", response_model=list[UserAdminView])
async def list_users(
    _admin: AdminUser,
    db: DB,
    skip: int = 0,
    limit: int = 100,
) -> list[User]:
    """List all registered users (paginated)."""
    result = await db.execute(select(User).order_by(User.created_at.desc()).offset(skip).limit(limit))
    return list(result.scalars().all())


@router.get("/users/{user_id}", response_model=UserAdminView)
async def get_user(user_id: str, _admin: AdminUser, db: DB) -> User:
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/users/{user_id}", response_model=UserAdminView)
async def update_user(user_id: str, body: UpdateUserRequest, admin: AdminUser, db: DB) -> User:
    """Change a user's role, active status, or email verification."""
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot modify your own account via admin API")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if body.role is not None:
        user.role = body.role
    if body.is_active is not None:
        user.is_active = body.is_active
    if body.email_verified is not None:
        user.email_verified = body.email_verified
    await db.commit()
    await db.refresh(user)
    return user


@router.delete("/users/{user_id}", status_code=204)
async def delete_user(user_id: str, admin: AdminUser, db: DB) -> None:
    """Hard-delete a user (cascades to enrollments, progress, etc.)."""
    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own account via admin API")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await db.delete(user)
    await db.commit()


# ── Course management ─────────────────────────────────────────────────────────


@router.get("/courses", response_model=list[CourseAdminView])
async def list_courses(
    _admin: AdminUser,
    db: DB,
    skip: int = 0,
    limit: int = 100,
) -> list[Course]:
    """List all courses (published and drafts)."""
    result = await db.execute(select(Course).order_by(Course.created_at.desc()).offset(skip).limit(limit))
    return list(result.scalars().all())


@router.patch("/courses/{course_id}", response_model=CourseAdminView)
async def update_course(course_id: str, body: UpdateCourseRequest, _admin: AdminUser, db: DB) -> Course:
    """Publish or unpublish a course."""
    result = await db.execute(select(Course).where(Course.id == course_id))
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if body.is_published is not None:
        course.is_published = body.is_published
    await db.commit()
    await db.refresh(course)
    return course


@router.delete("/courses/{course_id}", status_code=204)
async def delete_course(course_id: str, _admin: AdminUser, db: DB) -> None:
    """Hard-delete a course."""
    result = await db.execute(select(Course).where(Course.id == course_id))
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    await db.delete(course)
    await db.commit()


# ── Stats ─────────────────────────────────────────────────────────────────────


@router.get("/stats")
async def get_stats(_admin: AdminUser, db: DB) -> dict:
    """Return basic platform statistics."""
    total_users = (await db.execute(select(func.count()).select_from(User))).scalar_one()
    total_courses = (await db.execute(select(func.count()).select_from(Course))).scalar_one()
    published_courses = (await db.execute(
        select(func.count()).select_from(Course).where(Course.is_published == True)  # noqa: E712
    )).scalar_one()
    total_enrollments = (await db.execute(select(func.count()).select_from(Enrollment))).scalar_one()
    return {
        "total_users": total_users,
        "total_courses": total_courses,
        "published_courses": published_courses,
        "total_enrollments": total_enrollments,
    }

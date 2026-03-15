"""Courses, modules, and lessons routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from slugify import slugify
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.models import Course, Enrollment, Lesson, LessonProgress, Module, User
from app.core.schemas import (
    CourseCreate,
    CourseOut,
    CourseSummary,
    CourseUpdate,
    LessonCreate,
    LessonOut,
    ModuleCreate,
    ModuleOut,
    PaginatedResponse,
)
from app.services.auth import get_current_user, require_instructor
from app.utils.logger import get_logger

router = APIRouter(prefix="/courses", tags=["courses"])
log = get_logger(__name__)


# ── Course catalog ────────────────────────────────────────────────────────────


@router.get("", response_model=PaginatedResponse[CourseSummary])
async def list_courses(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    tag: str | None = Query(None),
    level: str | None = Query(None),
    search: str | None = Query(None),
) -> PaginatedResponse[CourseSummary]:
    """Public course catalog."""
    q = select(Course).where(Course.is_published == True).options(selectinload(Course.instructor))  # noqa: E712
    if tag:
        q = q.where(Course.tags.contains([tag]))
    if level:
        q = q.where(Course.level == level)
    if search:
        q = q.where(Course.title.ilike(f"%{search}%"))

    total_result = await db.execute(select(func.count()).select_from(q.subquery()))
    total = total_result.scalar_one()
    result = await db.execute(q.offset((page - 1) * page_size).limit(page_size))
    courses = result.scalars().all()

    items: list[CourseSummary] = []
    for c in courses:
        lesson_count = await _count_lessons(db, c.id)
        enrolled_count = await _count_enrollments(db, c.id)
        items.append(CourseSummary(
            id=c.id, slug=c.slug, title=c.title, subtitle=c.subtitle,
            thumbnail_url=c.thumbnail_url, level=c.level, tags=c.tags,
            is_free=c.is_free, instructor=c.instructor,
            lesson_count=lesson_count, enrolled_count=enrolled_count,
        ))

    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size, pages=max(1, -(-total // page_size)))


@router.get("/{slug}", response_model=CourseOut)
async def get_course(
    slug: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User | None, Depends(lambda: None)] = None,
) -> CourseOut:
    """Get a single published course by slug."""
    result = await db.execute(
        select(Course).where(Course.slug == slug, Course.is_published == True)  # noqa: E712
        .options(selectinload(Course.instructor), selectinload(Course.modules).selectinload(Module.lessons))
    )
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(404, detail="Course not found")

    lesson_count = await _count_lessons(db, course.id)
    enrolled_count = await _count_enrollments(db, course.id)
    return CourseOut(
        id=course.id, slug=course.slug, title=course.title, subtitle=course.subtitle,
        description=course.description, thumbnail_url=course.thumbnail_url, level=course.level,
        tags=course.tags, prerequisites=course.prerequisites, is_published=course.is_published,
        is_free=course.is_free, instructor=course.instructor, created_at=course.created_at,
        updated_at=course.updated_at, lesson_count=lesson_count, enrolled_count=enrolled_count,
    )


# ── Instructor course management ──────────────────────────────────────────────


@router.post("", status_code=201, response_model=CourseOut)
async def create_course(
    body: CourseCreate,
    instructor: Annotated[User, Depends(require_instructor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CourseOut:
    slug = slugify(body.title)
    existing = await db.execute(select(Course).where(Course.slug == slug))
    if existing.scalar_one_or_none():
        slug = f"{slug}-{str(instructor.id)[:6]}"

    course = Course(slug=slug, instructor_id=instructor.id, **body.model_dump())
    db.add(course)
    await db.flush()
    await db.refresh(course, ["instructor"])
    log.info("Course created: %s by %s", course.slug, instructor.username)
    return CourseOut(
        id=course.id, slug=course.slug, title=course.title, subtitle=course.subtitle,
        description=course.description, thumbnail_url=course.thumbnail_url, level=course.level,
        tags=course.tags, prerequisites=course.prerequisites, is_published=course.is_published,
        is_free=course.is_free, instructor=course.instructor, created_at=course.created_at,
        updated_at=course.updated_at,
    )


@router.patch("/{slug}", response_model=CourseOut)
async def update_course(
    slug: str,
    body: CourseUpdate,
    instructor: Annotated[User, Depends(require_instructor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CourseOut:
    course = await _get_owned_course(db, slug, instructor.id)
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(course, field, value)
    await db.refresh(course, ["instructor"])
    return CourseOut(
        id=course.id, slug=course.slug, title=course.title, subtitle=course.subtitle,
        description=course.description, thumbnail_url=course.thumbnail_url, level=course.level,
        tags=course.tags, prerequisites=course.prerequisites, is_published=course.is_published,
        is_free=course.is_free, instructor=course.instructor, created_at=course.created_at,
        updated_at=course.updated_at,
    )


@router.delete("/{slug}", status_code=204)
async def delete_course(
    slug: str,
    instructor: Annotated[User, Depends(require_instructor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    course = await _get_owned_course(db, slug, instructor.id)
    await db.delete(course)


# ── Modules ───────────────────────────────────────────────────────────────────


@router.post("/{slug}/modules", status_code=201, response_model=ModuleOut)
async def add_module(
    slug: str,
    body: ModuleCreate,
    instructor: Annotated[User, Depends(require_instructor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ModuleOut:
    course = await _get_owned_course(db, slug, instructor.id)
    module = Module(course_id=course.id, **body.model_dump())
    db.add(module)
    await db.flush()
    return ModuleOut(id=module.id, course_id=module.course_id, title=module.title, description=module.description, position=module.position)


# ── Lessons ───────────────────────────────────────────────────────────────────


@router.post("/{slug}/modules/{module_id}/lessons", status_code=201, response_model=LessonOut)
async def add_lesson(
    slug: str,
    module_id: str,
    body: LessonCreate,
    instructor: Annotated[User, Depends(require_instructor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> LessonOut:
    course = await _get_owned_course(db, slug, instructor.id)
    mod_result = await db.execute(select(Module).where(Module.id == module_id, Module.course_id == course.id))
    module = mod_result.scalar_one_or_none()
    if not module:
        raise HTTPException(404, detail="Module not found")
    lesson = Lesson(module_id=module.id, **body.model_dump())
    db.add(lesson)
    await db.flush()
    return LessonOut(id=lesson.id, module_id=lesson.module_id, title=lesson.title, lesson_type=lesson.lesson_type, content_md=lesson.content_md, video_url=lesson.video_url, video_duration_seconds=lesson.video_duration_seconds, position=lesson.position, is_preview=lesson.is_preview)


@router.get("/{slug}/lessons/{lesson_id}", response_model=LessonOut)
async def get_lesson(
    slug: str,
    lesson_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> LessonOut:
    """Get lesson content. Requires enrollment unless is_preview."""
    lesson = await _get_lesson(db, lesson_id, slug)
    if not lesson.is_preview:
        enrolled = await db.execute(
            select(Enrollment).where(Enrollment.learner_id == current_user.id, Enrollment.course_id == lesson.module.course_id)
        )
        if not enrolled.scalar_one_or_none():
            raise HTTPException(403, detail="Enroll in the course to access this lesson")
    return LessonOut(id=lesson.id, module_id=lesson.module_id, title=lesson.title, lesson_type=lesson.lesson_type, content_md=lesson.content_md, video_url=lesson.video_url, video_duration_seconds=lesson.video_duration_seconds, position=lesson.position, is_preview=lesson.is_preview)


# ── Enrollment ────────────────────────────────────────────────────────────────


@router.post("/{slug}/enroll", status_code=201)
async def enroll(
    slug: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    result = await db.execute(select(Course).where(Course.slug == slug, Course.is_published == True))  # noqa: E712
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(404, detail="Course not found")
    existing = await db.execute(select(Enrollment).where(Enrollment.learner_id == current_user.id, Enrollment.course_id == course.id))
    if existing.scalar_one_or_none():
        raise HTTPException(409, detail="Already enrolled")
    db.add(Enrollment(learner_id=current_user.id, course_id=course.id))
    log.info("User %s enrolled in %s", current_user.username, slug)
    return {"message": "Enrolled successfully"}


# ── Progress ──────────────────────────────────────────────────────────────────


@router.post("/{slug}/lessons/{lesson_id}/progress")
async def mark_lesson_progress(
    slug: str,
    lesson_id: str,
    completed: bool,
    watch_seconds: int = 0,
    current_user: Annotated[User, Depends(get_current_user)] = None,
    db: Annotated[AsyncSession, Depends(get_db)] = None,
) -> dict:
    lesson = await _get_lesson(db, lesson_id, slug)
    result = await db.execute(select(LessonProgress).where(LessonProgress.learner_id == current_user.id, LessonProgress.lesson_id == lesson.id))
    prog = result.scalar_one_or_none()
    from datetime import UTC, datetime
    if prog:
        prog.watch_seconds = max(prog.watch_seconds, watch_seconds)
        if completed and not prog.completed:
            prog.completed = True
            prog.completed_at = datetime.now(UTC)
    else:
        prog = LessonProgress(learner_id=current_user.id, lesson_id=lesson.id, completed=completed, watch_seconds=watch_seconds, completed_at=datetime.now(UTC) if completed else None)
        db.add(prog)
    return {"message": "Progress updated"}


# ── Helpers ───────────────────────────────────────────────────────────────────


async def _get_owned_course(db: AsyncSession, slug: str, instructor_id: str) -> Course:
    result = await db.execute(select(Course).where(Course.slug == slug, Course.instructor_id == instructor_id))
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(404, detail="Course not found or not owned by you")
    return course


async def _get_lesson(db: AsyncSession, lesson_id: str, course_slug: str) -> Lesson:
    result = await db.execute(
        select(Lesson)
        .where(Lesson.id == lesson_id)
        .options(selectinload(Lesson.module).selectinload(Module.course))
    )
    lesson = result.scalar_one_or_none()
    if not lesson or lesson.module.course.slug != course_slug:
        raise HTTPException(404, detail="Lesson not found")
    return lesson


async def _count_lessons(db: AsyncSession, course_id: str) -> int:
    result = await db.execute(
        select(func.count(Lesson.id))
        .join(Module, Module.id == Lesson.module_id)
        .where(Module.course_id == course_id)
    )
    return result.scalar_one()


async def _count_enrollments(db: AsyncSession, course_id: str) -> int:
    result = await db.execute(select(func.count(Enrollment.id)).where(Enrollment.course_id == course_id))
    return result.scalar_one()

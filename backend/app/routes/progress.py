"""Progress and certificate routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.models import Certificate, Course, Enrollment, Lesson, LessonProgress, Module, User
from app.core.schemas import CertificateOut, CourseProgressOut
from app.services.auth import get_current_user
from app.services.certificate import generate_certificate_pdf
from app.utils.logger import get_logger

router = APIRouter(tags=["progress"])
log = get_logger(__name__)


@router.get("/courses/{slug}/progress", response_model=CourseProgressOut)
async def get_course_progress(
    slug: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> CourseProgressOut:
    """Return completion progress for the current user in a course."""
    course = await _get_enrolled_course(db, slug, current_user.id)

    total_result = await db.execute(
        select(func.count(Lesson.id)).join(Module, Module.id == Lesson.module_id).where(Module.course_id == course.id)
    )
    total = total_result.scalar_one()

    done_result = await db.execute(
        select(func.count(LessonProgress.id))
        .join(Lesson, Lesson.id == LessonProgress.lesson_id)
        .join(Module, Module.id == Lesson.module_id)
        .where(Module.course_id == course.id, LessonProgress.learner_id == current_user.id, LessonProgress.completed == True)  # noqa: E712
    )
    done = done_result.scalar_one()
    pct = round((done / total) * 100, 1) if total > 0 else 0.0
    completed = total > 0 and done == total

    # Auto-issue certificate on first completion
    if completed:
        existing = await db.execute(select(Certificate).where(Certificate.learner_id == current_user.id, Certificate.course_id == course.id))
        if not existing.scalar_one_or_none():
            cert = Certificate(learner_id=current_user.id, course_id=course.id)
            db.add(cert)
            log.info("Certificate issued: %s for %s", current_user.username, slug)

    return CourseProgressOut(course_id=course.id, total_lessons=total, completed_lessons=done, progress_percent=pct, completed=completed)


@router.get("/users/me/certificates", response_model=list[CertificateOut])
async def my_certificates(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[CertificateOut]:
    """List all certificates issued to the current user."""
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Certificate)
        .where(Certificate.learner_id == current_user.id)
        .options(selectinload(Certificate.course), selectinload(Certificate.learner))
    )
    certs = result.scalars().all()
    from app.core.config import settings
    return [
        CertificateOut(
            id=c.id, course_id=c.course_id, course_title=c.course.title,
            learner_name=current_user.full_name or current_user.username,
            issued_at=c.issued_at, pdf_url=c.pdf_url, verify_token=c.verify_token,
            verify_url=f"{settings.site_url}/verify/{c.verify_token}",
        )
        for c in certs
    ]


@router.get("/certificates/{token}/verify")
async def verify_certificate(token: str, db: Annotated[AsyncSession, Depends(get_db)]) -> dict:
    """Public endpoint to verify a certificate by its unique token."""
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Certificate).where(Certificate.verify_token == token)
        .options(selectinload(Certificate.course), selectinload(Certificate.learner))
    )
    cert = result.scalar_one_or_none()
    if not cert:
        raise HTTPException(404, detail="Certificate not found")
    return {
        "valid": True,
        "learner": cert.learner.full_name or cert.learner.username,
        "course": cert.course.title,
        "issued_at": cert.issued_at.isoformat(),
    }


@router.get("/certificates/{token}/pdf")
async def download_certificate_pdf(token: str, db: Annotated[AsyncSession, Depends(get_db)]) -> Response:
    """Download certificate as PDF."""
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(Certificate).where(Certificate.verify_token == token)
        .options(selectinload(Certificate.course), selectinload(Certificate.learner))
    )
    cert = result.scalar_one_or_none()
    if not cert:
        raise HTTPException(404, detail="Certificate not found")
    pdf_bytes = await generate_certificate_pdf(cert)
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="certificate-{token[:8]}.pdf"'})


# ── Helper ────────────────────────────────────────────────────────────────────


async def _get_enrolled_course(db: AsyncSession, slug: str, learner_id: str) -> Course:
    result = await db.execute(select(Course).where(Course.slug == slug))
    course = result.scalar_one_or_none()
    if not course:
        raise HTTPException(404, detail="Course not found")
    enroll = await db.execute(select(Enrollment).where(Enrollment.learner_id == learner_id, Enrollment.course_id == course.id))
    if not enroll.scalar_one_or_none():
        raise HTTPException(403, detail="Not enrolled in this course")
    return course

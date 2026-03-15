"""Quiz routes – create quiz, submit attempt, get results."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.models import Lesson, Module, Question, Quiz, QuizAttempt, User
from app.core.schemas import QuestionOut, QuizCreate, QuizOut, QuizResult, QuizSubmit
from app.services.auth import get_current_user, require_instructor
from app.utils.logger import get_logger

router = APIRouter(prefix="/courses", tags=["quizzes"])
log = get_logger(__name__)


@router.post("/{slug}/lessons/{lesson_id}/quiz", status_code=201, response_model=QuizOut)
async def create_quiz(
    slug: str,
    lesson_id: str,
    body: QuizCreate,
    instructor: Annotated[User, Depends(require_instructor)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> QuizOut:
    """Attach a quiz to a lesson (instructor only)."""
    lesson = await _get_lesson_owned(db, lesson_id, slug, instructor.id)
    if lesson.quiz:
        raise HTTPException(409, detail="Lesson already has a quiz")
    quiz = Quiz(lesson_id=lesson.id, title=body.title, pass_score=body.pass_score, max_attempts=body.max_attempts)
    db.add(quiz)
    await db.flush()
    for i, q in enumerate(body.questions):
        question = Question(quiz_id=quiz.id, position=i, **q.model_dump())
        db.add(question)
    await db.flush()
    await db.refresh(quiz, ["questions"])
    return _quiz_out(quiz)


@router.get("/{slug}/lessons/{lesson_id}/quiz", response_model=QuizOut)
async def get_quiz(
    slug: str,
    lesson_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> QuizOut:
    """Get quiz for a lesson (learner-safe: no correct_answers exposed)."""
    lesson = await _get_lesson(db, lesson_id)
    if not lesson.quiz:
        raise HTTPException(404, detail="No quiz for this lesson")
    return _quiz_out(lesson.quiz)


@router.post("/{slug}/lessons/{lesson_id}/quiz/submit", response_model=QuizResult)
async def submit_quiz(
    slug: str,
    lesson_id: str,
    body: QuizSubmit,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> QuizResult:
    """Grade a quiz attempt."""
    lesson = await _get_lesson(db, lesson_id)
    quiz = lesson.quiz
    if not quiz:
        raise HTTPException(404, detail="No quiz for this lesson")

    # Check attempt count
    prev = await db.execute(select(QuizAttempt).where(QuizAttempt.quiz_id == quiz.id, QuizAttempt.learner_id == current_user.id))
    attempt_count = len(prev.scalars().all())
    if attempt_count >= quiz.max_attempts:
        raise HTTPException(429, detail=f"Maximum {quiz.max_attempts} attempts reached")

    # Grade
    total_points = sum(q.points for q in quiz.questions)
    earned_points = 0.0
    feedback: dict[str, dict] = {}
    correct_count = 0

    for question in quiz.questions:
        chosen = set(body.answers.get(question.id, []))
        correct = set(question.correct_answers)
        is_correct = False

        if question.question_type.value in ("mcq", "true_false"):
            is_correct = chosen == correct
        elif question.question_type.value == "multi_select":
            is_correct = chosen == correct
        elif question.question_type.value == "short_answer":
            is_correct = bool(chosen & correct)  # fuzzy match via answer list

        if is_correct:
            earned_points += question.points
            correct_count += 1

        feedback[question.id] = {"correct": is_correct, "explanation": question.explanation or ""}

    score = round((earned_points / total_points) * 100, 1) if total_points > 0 else 0.0
    passed = score >= quiz.pass_score
    attempt = QuizAttempt(quiz_id=quiz.id, learner_id=current_user.id, answers=body.answers, score=score, passed=passed)
    db.add(attempt)
    await db.flush()
    return QuizResult(
        attempt_id=attempt.id, score=score, passed=passed, pass_score=quiz.pass_score,
        correct_count=correct_count, total_questions=len(quiz.questions), feedback=feedback,
    )


# ── Helpers ───────────────────────────────────────────────────────────────────


async def _get_lesson(db: AsyncSession, lesson_id: str) -> Lesson:
    result = await db.execute(select(Lesson).where(Lesson.id == lesson_id).options(selectinload(Lesson.quiz).selectinload(Quiz.questions)))
    lesson = result.scalar_one_or_none()
    if not lesson:
        raise HTTPException(404, detail="Lesson not found")
    return lesson


async def _get_lesson_owned(db: AsyncSession, lesson_id: str, course_slug: str, instructor_id: str) -> Lesson:
    result = await db.execute(
        select(Lesson)
        .where(Lesson.id == lesson_id)
        .options(selectinload(Lesson.module).selectinload(Module.course), selectinload(Lesson.quiz))
    )
    lesson = result.scalar_one_or_none()
    if not lesson or lesson.module.course.slug != course_slug or lesson.module.course.instructor_id != instructor_id:
        raise HTTPException(404, detail="Lesson not found or not owned by you")
    return lesson


def _quiz_out(quiz: Quiz) -> QuizOut:
    return QuizOut(
        id=quiz.id, lesson_id=quiz.lesson_id, title=quiz.title,
        pass_score=quiz.pass_score, max_attempts=quiz.max_attempts,
        questions=[
            QuestionOut(id=q.id, question_type=q.question_type, body=q.body, choices=q.choices, points=q.points, position=q.position)
            for q in sorted(quiz.questions, key=lambda x: x.position)
        ],
    )

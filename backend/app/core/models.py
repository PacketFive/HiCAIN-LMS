"""
SQLAlchemy ORM models for PacketFive LMS.

Tables:
  users           – registered learners and instructors
  courses         – top-level course entries
  modules         – ordered sections within a course
  lessons         – individual learning units within a module
  enrollments     – learner ↔ course relationship
  lesson_progress – per-lesson completion tracking
  quizzes         – one quiz per lesson (optional)
  questions       – quiz questions (MCQ, multi-select, true/false, short-answer)
  quiz_attempts   – a learner's attempt at a quiz
  certificates    – issued upon course completion
"""

# ── Enums ──────────────────────────────────────────────────────────────────────
import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UserRole(enum.StrEnum):
    learner             = "learner"
    instructor          = "instructor"
    teaching_assistant  = "teaching_assistant"   # TA – assists instructor in a course
    research_assistant  = "research_assistant"   # RA – research/content contributor
    course_admin        = "course_admin"         # CA – manages course settings, enrolments
    admin               = "admin"                # LMS platform administrator


class CourseLevel(enum.StrEnum):
    beginner     = "beginner"
    intermediate = "intermediate"
    advanced     = "advanced"


class LessonType(enum.StrEnum):
    video    = "video"
    article  = "article"
    lab      = "lab"


class QuestionType(enum.StrEnum):
    mcq          = "mcq"           # single correct answer
    multi_select = "multi_select"  # multiple correct answers
    true_false   = "true_false"
    short_answer = "short_answer"


# ── Users ─────────────────────────────────────────────────────────────────────


class User(Base):
    """Registered user – learner, instructor, or admin."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)   # None for SSO-only accounts
    full_name: Mapped[str | None] = mapped_column(String(255))
    bio: Mapped[str | None] = mapped_column(Text)
    avatar_url: Mapped[str | None] = mapped_column(String(512))
    role: Mapped[str] = mapped_column(Enum(UserRole), default=UserRole.learner)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_code: Mapped[str | None] = mapped_column(String(10))
    code_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # OAuth / SSO
    oauth_provider: Mapped[str | None] = mapped_column(String(32))    # e.g. "google"
    google_id: Mapped[str | None] = mapped_column(String(128), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    courses_taught: Mapped[list["Course"]] = relationship("Course", back_populates="instructor", foreign_keys="Course.instructor_id")
    enrollments: Mapped[list["Enrollment"]] = relationship("Enrollment", back_populates="learner")
    quiz_attempts: Mapped[list["QuizAttempt"]] = relationship("QuizAttempt", back_populates="learner")
    certificates: Mapped[list["Certificate"]] = relationship("Certificate", back_populates="learner")


# ── Courses ───────────────────────────────────────────────────────────────────


class Course(Base):
    """Top-level course entry."""

    __tablename__ = "courses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    subtitle: Mapped[str | None] = mapped_column(String(512))
    description: Mapped[str | None] = mapped_column(Text)
    thumbnail_url: Mapped[str | None] = mapped_column(String(512))
    level: Mapped[str] = mapped_column(Enum(CourseLevel), default=CourseLevel.intermediate)
    tags: Mapped[list | None] = mapped_column(JSON)            # ["CUDA","GPU","HPC"]
    prerequisites: Mapped[list | None] = mapped_column(JSON)   # list of course slugs
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    is_free: Mapped[bool] = mapped_column(Boolean, default=True)
    instructor_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    # Relationships
    instructor: Mapped["User"] = relationship("User", back_populates="courses_taught", foreign_keys=[instructor_id])
    modules: Mapped[list["Module"]] = relationship("Module", back_populates="course", order_by="Module.position", cascade="all, delete-orphan")
    enrollments: Mapped[list["Enrollment"]] = relationship("Enrollment", back_populates="course")
    certificates: Mapped[list["Certificate"]] = relationship("Certificate", back_populates="course")


class Module(Base):
    """Ordered section within a course (e.g., 'Chapter 1: GPU Architecture')."""

    __tablename__ = "modules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    course_id: Mapped[str] = mapped_column(String(36), ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer, default=0)

    course: Mapped["Course"] = relationship("Course", back_populates="modules")
    lessons: Mapped[list["Lesson"]] = relationship("Lesson", back_populates="module", order_by="Lesson.position", cascade="all, delete-orphan")


class Lesson(Base):
    """Individual learning unit – video, article, or lab."""

    __tablename__ = "lessons"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    module_id: Mapped[str] = mapped_column(String(36), ForeignKey("modules.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    lesson_type: Mapped[str] = mapped_column(Enum(LessonType), default=LessonType.video)
    content_md: Mapped[str | None] = mapped_column(Text)        # Markdown body
    video_url: Mapped[str | None] = mapped_column(String(512))  # YouTube / Vimeo embed URL
    video_duration_seconds: Mapped[int | None] = mapped_column(Integer)
    position: Mapped[int] = mapped_column(Integer, default=0)
    is_preview: Mapped[bool] = mapped_column(Boolean, default=False)  # free preview

    module: Mapped["Module"] = relationship("Module", back_populates="lessons")
    quiz: Mapped["Quiz | None"] = relationship("Quiz", back_populates="lesson", uselist=False, cascade="all, delete-orphan")
    progress_records: Mapped[list["LessonProgress"]] = relationship("LessonProgress", back_populates="lesson")


# ── Enrollment & Progress ─────────────────────────────────────────────────────


class Enrollment(Base):
    """Learner ↔ course enrolment."""

    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("learner_id", "course_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    learner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    course_id: Mapped[str] = mapped_column(String(36), ForeignKey("courses.id"), nullable=False)
    enrolled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    learner: Mapped["User"] = relationship("User", back_populates="enrollments")
    course: Mapped["Course"] = relationship("Course", back_populates="enrollments")


class LessonProgress(Base):
    """Per-lesson completion tracking for a learner."""

    __tablename__ = "lesson_progress"
    __table_args__ = (UniqueConstraint("learner_id", "lesson_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    learner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    lesson_id: Mapped[str] = mapped_column(String(36), ForeignKey("lessons.id"), nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    watch_seconds: Mapped[int] = mapped_column(Integer, default=0)  # video progress
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    learner: Mapped["User"] = relationship("User")
    lesson: Mapped["Lesson"] = relationship("Lesson", back_populates="progress_records")


# ── Quiz engine ───────────────────────────────────────────────────────────────


class Quiz(Base):
    """Quiz attached to a lesson."""

    __tablename__ = "quizzes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lesson_id: Mapped[str] = mapped_column(String(36), ForeignKey("lessons.id", ondelete="CASCADE"), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    pass_score: Mapped[float] = mapped_column(Float, default=70.0)  # percentage
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)

    lesson: Mapped["Lesson"] = relationship("Lesson", back_populates="quiz")
    questions: Mapped[list["Question"]] = relationship("Question", back_populates="quiz", order_by="Question.position", cascade="all, delete-orphan")
    attempts: Mapped[list["QuizAttempt"]] = relationship("QuizAttempt", back_populates="quiz")


class Question(Base):
    """A question within a quiz."""

    __tablename__ = "questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    quiz_id: Mapped[str] = mapped_column(String(36), ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False)
    question_type: Mapped[str] = mapped_column(Enum(QuestionType), default=QuestionType.mcq)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    choices: Mapped[list | None] = mapped_column(JSON)       # [{"id":"a","text":"..."}]
    correct_answers: Mapped[list] = mapped_column(JSON)      # ["a"] or ["a","b"]
    explanation: Mapped[str | None] = mapped_column(Text)
    points: Mapped[float] = mapped_column(Float, default=1.0)
    position: Mapped[int] = mapped_column(Integer, default=0)

    quiz: Mapped["Quiz"] = relationship("Quiz", back_populates="questions")


class QuizAttempt(Base):
    """A learner's graded attempt at a quiz."""

    __tablename__ = "quiz_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    quiz_id: Mapped[str] = mapped_column(String(36), ForeignKey("quizzes.id"), nullable=False)
    learner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    answers: Mapped[dict] = mapped_column(JSON)   # {question_id: [chosen_answer_ids]}
    score: Mapped[float] = mapped_column(Float)   # percentage
    passed: Mapped[bool] = mapped_column(Boolean)
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    quiz: Mapped["Quiz"] = relationship("Quiz", back_populates="attempts")
    learner: Mapped["User"] = relationship("User", back_populates="quiz_attempts")


# ── Certificates ──────────────────────────────────────────────────────────────


class Certificate(Base):
    """Completion certificate issued to a learner for finishing a course."""

    __tablename__ = "certificates"
    __table_args__ = (UniqueConstraint("learner_id", "course_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    learner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    course_id: Mapped[str] = mapped_column(String(36), ForeignKey("courses.id"), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    pdf_url: Mapped[str | None] = mapped_column(String(512))
    verify_token: Mapped[str] = mapped_column(String(64), unique=True, default=lambda: str(uuid.uuid4()).replace("-", ""))

    learner: Mapped["User"] = relationship("User", back_populates="certificates")
    course: Mapped["Course"] = relationship("Course", back_populates="certificates")

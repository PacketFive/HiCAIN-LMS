"""Pydantic v2 request/response schemas for PacketFive LMS."""

from __future__ import annotations

from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.models import CourseLevel, LessonType, QuestionType, UserRole

T = TypeVar("T")

# ── Auth ──────────────────────────────────────────────────────────────────────


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = None

    @field_validator("username")
    @classmethod
    def username_alphanumeric(cls, v: str) -> str:
        if not v.replace("-", "").replace("_", "").isalnum():
            raise ValueError("Username may only contain letters, numbers, hyphens, and underscores")
        return v.lower()


class LoginRequest(BaseModel):
    username: str
    password: str


class VerifyEmailRequest(BaseModel):
    email: EmailStr
    code: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class RefreshRequest(BaseModel):
    refresh_token: str


class GoogleCallbackResponse(BaseModel):
    """Returned after a successful Google SSO login/registration."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    is_new_user: bool   # True if the account was just created via SSO


# ── Users ─────────────────────────────────────────────────────────────────────


class UserOut(BaseModel):
    id: str
    username: str
    email: str
    full_name: str | None
    bio: str | None
    avatar_url: str | None
    role: UserRole
    email_verified: bool
    oauth_provider: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    full_name: str | None = None
    bio: str | None = None
    avatar_url: str | None = None


# ── Courses ───────────────────────────────────────────────────────────────────


class CourseCreate(BaseModel):
    title: str = Field(min_length=5, max_length=255)
    subtitle: str | None = None
    description: str | None = None
    level: CourseLevel = CourseLevel.intermediate
    tags: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    is_free: bool = True


class CourseUpdate(BaseModel):
    title: str | None = None
    subtitle: str | None = None
    description: str | None = None
    level: CourseLevel | None = None
    tags: list[str] | None = None
    prerequisites: list[str] | None = None
    is_free: bool | None = None
    is_published: bool | None = None


class InstructorSummary(BaseModel):
    id: str
    username: str
    full_name: str | None
    avatar_url: str | None
    model_config = {"from_attributes": True}


class CourseOut(BaseModel):
    id: str
    slug: str
    title: str
    subtitle: str | None
    description: str | None
    thumbnail_url: str | None
    level: CourseLevel
    tags: list[str] | None
    prerequisites: list[str] | None
    is_published: bool
    is_free: bool
    instructor: InstructorSummary
    created_at: datetime
    updated_at: datetime
    # Computed fields (populated by route handlers)
    lesson_count: int = 0
    enrolled_count: int = 0
    is_enrolled: bool = False

    model_config = {"from_attributes": True}


class CourseSummary(BaseModel):
    id: str
    slug: str
    title: str
    subtitle: str | None
    thumbnail_url: str | None
    level: CourseLevel
    tags: list[str] | None
    is_free: bool
    instructor: InstructorSummary
    lesson_count: int = 0
    enrolled_count: int = 0

    model_config = {"from_attributes": True}


# ── Modules ───────────────────────────────────────────────────────────────────


class ModuleCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: str | None = None
    position: int = 0


class ModuleOut(BaseModel):
    id: str
    course_id: str
    title: str
    description: str | None
    position: int
    lessons: list[LessonSummary] = []

    model_config = {"from_attributes": True}


# ── Lessons ───────────────────────────────────────────────────────────────────


class LessonCreate(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    lesson_type: LessonType = LessonType.video
    content_md: str | None = None
    video_url: str | None = None
    video_duration_seconds: int | None = None
    position: int = 0
    is_preview: bool = False


class LessonSummary(BaseModel):
    id: str
    title: str
    lesson_type: LessonType
    video_duration_seconds: int | None
    position: int
    is_preview: bool
    has_quiz: bool = False

    model_config = {"from_attributes": True}


class LessonOut(BaseModel):
    id: str
    module_id: str
    title: str
    lesson_type: LessonType
    content_md: str | None
    video_url: str | None
    video_duration_seconds: int | None
    position: int
    is_preview: bool

    model_config = {"from_attributes": True}


# ── Quiz ──────────────────────────────────────────────────────────────────────


class QuestionCreate(BaseModel):
    question_type: QuestionType = QuestionType.mcq
    body: str
    choices: list[dict] | None = None  # [{"id":"a","text":"..."}]
    correct_answers: list[str]
    explanation: str | None = None
    points: float = 1.0
    position: int = 0


class QuizCreate(BaseModel):
    title: str
    pass_score: float = 70.0
    max_attempts: int = 3
    questions: list[QuestionCreate]


class QuestionOut(BaseModel):
    id: str
    question_type: QuestionType
    body: str
    choices: list[dict] | None
    points: float
    position: int
    # NOTE: correct_answers and explanation omitted from learner-facing responses

    model_config = {"from_attributes": True}


class QuizOut(BaseModel):
    id: str
    lesson_id: str
    title: str
    pass_score: float
    max_attempts: int
    questions: list[QuestionOut]

    model_config = {"from_attributes": True}


class QuizSubmit(BaseModel):
    answers: dict[str, list[str]]  # {question_id: [chosen_ids]}


class QuizResult(BaseModel):
    attempt_id: str
    score: float
    passed: bool
    pass_score: float
    correct_count: int
    total_questions: int
    feedback: dict[str, dict]  # {question_id: {correct, explanation}}


# ── Progress ──────────────────────────────────────────────────────────────────


class LessonProgressUpdate(BaseModel):
    completed: bool = False
    watch_seconds: int = 0


class CourseProgressOut(BaseModel):
    course_id: str
    total_lessons: int
    completed_lessons: int
    progress_percent: float
    completed: bool


# ── Certificates ──────────────────────────────────────────────────────────────


class CertificateOut(BaseModel):
    id: str
    course_id: str
    course_title: str
    learner_name: str
    issued_at: datetime
    pdf_url: str | None
    verify_token: str
    verify_url: str

    model_config = {"from_attributes": True}


# ── Pagination ────────────────────────────────────────────────────────────────


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    pages: int

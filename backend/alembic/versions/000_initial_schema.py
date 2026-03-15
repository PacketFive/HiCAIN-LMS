"""Initial schema – create all base tables.

Creates the full initial schema from SQLAlchemy models.
Migration 001 (SSO columns) depends on this.

Revision ID: 000
Revises: –
Create Date: 2026-03-11
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "000"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # userrole enum (base values only — 001 adds TA/RA/CA)
    userrole = sa.Enum(
        "learner", "instructor", "admin",
        name="userrole",
    )
    courselevel = sa.Enum("beginner", "intermediate", "advanced", name="courselevel")
    lessontype  = sa.Enum("video", "article", "lab", name="lessontype")
    questiontype = sa.Enum("mcq", "multi_select", "true_false", "short_answer", name="questiontype")

    op.create_table(
        "users",
        sa.Column("id",                sa.String(36),  primary_key=True),
        sa.Column("username",          sa.String(80),  nullable=False, unique=True),
        sa.Column("email",             sa.String(255), nullable=False, unique=True),
        sa.Column("hashed_password",   sa.String(255), nullable=False),
        sa.Column("full_name",         sa.String(255), nullable=True),
        sa.Column("bio",               sa.Text,        nullable=True),
        sa.Column("avatar_url",        sa.String(512), nullable=True),
        sa.Column("role",              userrole,       nullable=False, server_default="learner"),
        sa.Column("is_active",         sa.Boolean,     nullable=False, server_default="true"),
        sa.Column("email_verified",    sa.Boolean,     nullable=False, server_default="false"),
        sa.Column("verification_code", sa.String(10),  nullable=True),
        sa.Column("code_expires_at",   sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at",        sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at",        sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "courses",
        sa.Column("id",            sa.String(36),  primary_key=True),
        sa.Column("slug",          sa.String(120), nullable=False, unique=True),
        sa.Column("title",         sa.String(255), nullable=False),
        sa.Column("subtitle",      sa.String(512), nullable=True),
        sa.Column("description",   sa.Text,        nullable=True),
        sa.Column("thumbnail_url", sa.String(512), nullable=True),
        sa.Column("level",         courselevel,    nullable=False, server_default="intermediate"),
        sa.Column("tags",          sa.JSON,        nullable=True),
        sa.Column("prerequisites", sa.JSON,        nullable=True),
        sa.Column("is_published",  sa.Boolean,     nullable=False, server_default="false"),
        sa.Column("is_free",       sa.Boolean,     nullable=False, server_default="true"),
        sa.Column("instructor_id", sa.String(36),  sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at",    sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at",    sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "modules",
        sa.Column("id",          sa.String(36),  primary_key=True),
        sa.Column("course_id",   sa.String(36),  sa.ForeignKey("courses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title",       sa.String(255), nullable=False),
        sa.Column("description", sa.Text,        nullable=True),
        sa.Column("position",    sa.Integer,     nullable=False, server_default="0"),
    )

    op.create_table(
        "lessons",
        sa.Column("id",                     sa.String(36),  primary_key=True),
        sa.Column("module_id",              sa.String(36),  sa.ForeignKey("modules.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title",                  sa.String(255), nullable=False),
        sa.Column("lesson_type",            lessontype,     nullable=False, server_default="video"),
        sa.Column("content_md",             sa.Text,        nullable=True),
        sa.Column("video_url",              sa.String(512), nullable=True),
        sa.Column("video_duration_seconds", sa.Integer,     nullable=True),
        sa.Column("position",               sa.Integer,     nullable=False, server_default="0"),
        sa.Column("is_preview",             sa.Boolean,     nullable=False, server_default="false"),
    )

    op.create_table(
        "enrollments",
        sa.Column("id",          sa.String(36), primary_key=True),
        sa.Column("learner_id",  sa.String(36), sa.ForeignKey("users.id"),   nullable=False),
        sa.Column("course_id",   sa.String(36), sa.ForeignKey("courses.id"), nullable=False),
        sa.Column("enrolled_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("completed_at",sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("learner_id", "course_id"),
    )

    op.create_table(
        "lesson_progress",
        sa.Column("id",            sa.String(36), primary_key=True),
        sa.Column("learner_id",    sa.String(36), sa.ForeignKey("users.id"),    nullable=False),
        sa.Column("lesson_id",     sa.String(36), sa.ForeignKey("lessons.id"),  nullable=False),
        sa.Column("completed",     sa.Boolean,    nullable=False, server_default="false"),
        sa.Column("watch_seconds", sa.Integer,    nullable=False, server_default="0"),
        sa.Column("completed_at",  sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("learner_id", "lesson_id"),
    )

    op.create_table(
        "quizzes",
        sa.Column("id",           sa.String(36),  primary_key=True),
        sa.Column("lesson_id",    sa.String(36),  sa.ForeignKey("lessons.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("title",        sa.String(255), nullable=False),
        sa.Column("pass_score",   sa.Float,       nullable=False, server_default="70.0"),
        sa.Column("max_attempts", sa.Integer,     nullable=False, server_default="3"),
    )

    op.create_table(
        "questions",
        sa.Column("id",              sa.String(36), primary_key=True),
        sa.Column("quiz_id",         sa.String(36), sa.ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_type",   questiontype,  nullable=False, server_default="mcq"),
        sa.Column("body",            sa.Text,       nullable=False),
        sa.Column("choices",         sa.JSON,       nullable=True),
        sa.Column("correct_answers", sa.JSON,       nullable=False),
        sa.Column("explanation",     sa.Text,       nullable=True),
        sa.Column("points",          sa.Float,      nullable=False, server_default="1.0"),
        sa.Column("position",        sa.Integer,    nullable=False, server_default="0"),
    )

    op.create_table(
        "quiz_attempts",
        sa.Column("id",           sa.String(36), primary_key=True),
        sa.Column("quiz_id",      sa.String(36), sa.ForeignKey("quizzes.id"),  nullable=False),
        sa.Column("learner_id",   sa.String(36), sa.ForeignKey("users.id"),    nullable=False),
        sa.Column("answers",      sa.JSON,       nullable=False),
        sa.Column("score",        sa.Float,      nullable=False),
        sa.Column("passed",       sa.Boolean,    nullable=False),
        sa.Column("attempted_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "certificates",
        sa.Column("id",           sa.String(36),  primary_key=True),
        sa.Column("learner_id",   sa.String(36),  sa.ForeignKey("users.id"),    nullable=False),
        sa.Column("course_id",    sa.String(36),  sa.ForeignKey("courses.id"),  nullable=False),
        sa.Column("issued_at",    sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("pdf_url",      sa.String(512), nullable=True),
        sa.Column("verify_token", sa.String(64),  nullable=False, unique=True),
        sa.UniqueConstraint("learner_id", "course_id"),
    )


def downgrade() -> None:
    op.drop_table("certificates")
    op.drop_table("quiz_attempts")
    op.drop_table("questions")
    op.drop_table("quizzes")
    op.drop_table("lesson_progress")
    op.drop_table("enrollments")
    op.drop_table("lessons")
    op.drop_table("modules")
    op.drop_table("courses")
    op.drop_table("users")
    for name in ("userrole", "courselevel", "lessontype", "questiontype"):
        sa.Enum(name=name).drop(op.get_bind(), checkfirst=True)

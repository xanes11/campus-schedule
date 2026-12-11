from datetime import time

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class Group(Base):
    __tablename__ = "groups"
    __table_args__ = (CheckConstraint("course BETWEEN 1 AND 6", name="groups_valid_course"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(32, collation="NOCASE"), unique=True)
    faculty: Mapped[str] = mapped_column(String(100))
    course: Mapped[int]


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100, collation="NOCASE"), unique=True)
    description: Mapped[str] = mapped_column(String(500))


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'student', 'teacher')", name="users_valid_role"),
        CheckConstraint(
            "(role = 'student' AND group_id IS NOT NULL) OR (role <> 'student' AND group_id IS NULL)",
            name="users_student_group",
        ),
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254, collation="NOCASE"), unique=True)
    password_hash: Mapped[str] = mapped_column(String(60))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(7))
    group_id: Mapped[int | None] = mapped_column(ForeignKey("groups.id", ondelete="RESTRICT"), index=True)


class ScheduleItem(Base):
    __tablename__ = "schedule_items"
    __table_args__ = (
        CheckConstraint("day_of_week BETWEEN 1 AND 6", name="schedule_valid_day"),
        CheckConstraint("pair_number BETWEEN 1 AND 12", name="schedule_valid_pair"),
        CheckConstraint("start_time < end_time", name="schedule_valid_time"),
        CheckConstraint(
            """(lesson_type = 'event' AND start_time IS NULL AND end_time IS NULL
                AND pair_number IS NULL AND teacher_id IS NULL AND room IS NULL AND NOT online)
            OR (lesson_type IN ('lecture', 'practice', 'lab') AND start_time IS NOT NULL
                AND end_time IS NOT NULL AND pair_number IS NOT NULL AND teacher_id IS NOT NULL
                AND ((online AND room IS NULL) OR (NOT online AND room IS NOT NULL)))""",
            name="schedule_valid_type",
        ),
        UniqueConstraint("group_id", "day_of_week", "pair_number", name="schedule_unique_group_slot"),
        Index("ix_schedule_day_time", "day_of_week", "start_time"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    day_of_week: Mapped[int]
    pair_number: Mapped[int | None]
    start_time: Mapped[time | None] = mapped_column(Time)
    end_time: Mapped[time | None] = mapped_column(Time)
    room: Mapped[str | None] = mapped_column(String(32), index=True)
    online: Mapped[bool] = mapped_column(default=False, server_default="0")
    stream: Mapped[str | None] = mapped_column(String(64))
    meeting_url: Mapped[str | None] = mapped_column(String(2048))
    meeting_id: Mapped[str | None] = mapped_column(String(24))
    meeting_code: Mapped[str | None] = mapped_column(String(32))
    lesson_type: Mapped[str] = mapped_column(String(8))
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id", ondelete="RESTRICT"))
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="RESTRICT"), index=True)
    teacher_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)

    group: Mapped[Group] = relationship(lazy="joined")
    subject: Mapped[Subject] = relationship(lazy="joined")
    teacher: Mapped[User | None] = relationship(lazy="joined")

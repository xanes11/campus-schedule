import json
import secrets
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from .course_schedules import GROUP_COURSES, PERSONAL_GROUP, add_course_schedules
from .db import Base, SessionLocal, begin_write
from .models import Group, ScheduleItem, Subject, User
from .schemas import ScheduleInput
from .security import initialize_secret, passwords

ZOOM_CONFIG = Path(__file__).resolve().parents[1] / "zoom.local.json"

SUBJECTS = {
    "web": "Frontend и Backend разработка",
    "sql": "Проектирование БД SQL II",
    "ecs": "Электротехника и цифровая схемотехника",
    "java": "Программирование на языке Java",
    "it": "Управление IT-проектами",
    "department": "Военная кафедра",
}

TEACHERS = {
    "teacher": "Жансеитова А.М.",
    "java": "Бельгибаева С.А.",
    "sql": "Кубегенова А.Д.",
    "it": "Тайман Д.Л.",
    "ecs": "Жукенов М.К.",
    "ecs-lab": "Ерсаинова А.В.",
}

# День, номер в течение дня, начало, окончание, предмет, тип, преподаватель, аудитория, поток.
# У онлайн-занятий отсутствует физическая аудитория.
LESSONS = [
    (1, 1, "08:00", "08:50", "web", "lecture", "teacher", None, "FBR 113251-2-L"),
    (1, 2, "09:00", "09:50", "sql", "lecture", "teacher", None, "PBSI 112241-4-L"),
    (2, 1, "14:00", "14:50", "ecs", "lecture", "ecs", None, "ECS 112151-6-L"),
    (2, 2, "17:00", "17:50", "java", "lecture", "java", "1427", "PYaJ 112261-1-L"),
    (2, 3, "18:00", "18:50", "it", "lecture", "it", "1427", "UIP 112251-2-L"),
    (2, 4, "19:00", "20:50", "sql", "lab", "sql", "2608", "PBSI 112242-14-Lab"),
    (3, 1, "16:00", "17:50", "it", "lab", "it", "2512", "UIP 112251-8-Lab"),
    (3, 2, "18:00", "19:50", "ecs", "lab", "ecs-lab", "2302Б", "ECS 112151-16-Lab"),
    (4, 1, "17:00", "19:50", "java", "lab", "java", "2515", "PYaJ 112261-3-Lab"),
    (5, 1, "17:00", "18:50", "web", "lab", "teacher", "1413", "FBR 113251-3-Lab"),
]


def add_timetable(db: Session, group: Group, primary_teacher: User) -> None:
    subjects = {key: Subject(name=name, description="") for key, name in SUBJECTS.items()}
    db.add_all(subjects.values())
    teachers = {"teacher": primary_teacher}
    for key, name in TEACHERS.items():
        if key != "teacher":
            teachers[key] = User(
                email=f"{key}@schedule.local", full_name=name, role="teacher",
                password_hash=passwords.hash(secrets.token_urlsafe(24)),
            )
            db.add(teachers[key])
    db.flush()

    meeting = json.loads(ZOOM_CONFIG.read_text(encoding="utf-8-sig")) if ZOOM_CONFIG.exists() else {}
    for day, number, start, end, subject, kind, teacher, room, stream in LESSONS:
        connection = meeting if subject == "ecs" and room is None else {}
        data = ScheduleInput(
            day_of_week=day, pair_number=number, start_time=start, end_time=end,
            subject_id=subjects[subject].id, group_id=group.id, teacher_id=teachers[teacher].id,
            lesson_type=kind, room=room, online=room is None, stream=stream, **connection,
        )
        db.add(ScheduleItem(**data.model_dump()))
    db.add(ScheduleItem(
        group_id=group.id, subject_id=subjects["department"].id, day_of_week=4, lesson_type="event",
    ))


def add_initial_data(db: Session) -> None:
    groups = {
        name: Group(name=name, faculty="КСиПО", course=course)
        for name, course in GROUP_COURSES.items()
    }
    db.add_all(groups.values())
    db.flush()
    group = groups[PERSONAL_GROUP]
    teacher = User(
        email="teacher@schedule.local", full_name=TEACHERS["teacher"], role="teacher",
        password_hash=passwords.hash("teacher123"),
    )
    db.add_all([
        teacher,
        User(email="admin@schedule.local", full_name="Спандияр Темирбаев", role="admin",
             password_hash=passwords.hash("admin123")),
        User(email="student@schedule.local", full_name=f"Студент {group.name}", role="student",
             group_id=group.id, password_hash=passwords.hash("student123")),
    ])
    add_timetable(db, group, teacher)
    add_course_schedules(db, groups)


def upgrade_schedule_table(db: Session) -> None:
    # SQLite требует пересоздать таблицу для изменения ограничений NOT NULL и CHECK.
    # Копирование и смена схемы выполняются внутри одной транзакции.
    db.execute(text("CREATE TEMP TABLE previous_lessons AS SELECT * FROM schedule_items"))
    ScheduleItem.__table__.drop(db.connection())
    ScheduleItem.__table__.create(db.connection())
    db.execute(text("""
        INSERT INTO schedule_items
            (id, day_of_week, pair_number, start_time, end_time, room,
             lesson_type, group_id, subject_id, teacher_id)
        SELECT id, day_of_week, pair_number, start_time, end_time, room,
               lesson_type, group_id, subject_id, teacher_id
        FROM previous_lessons
    """))
    db.execute(text("DROP TABLE previous_lessons"))


def initialize_database() -> None:
    with SessionLocal() as db:
        begin_write(db)
        Base.metadata.create_all(db.connection())
        initialize_secret()
        version = db.scalar(text("PRAGMA user_version"))
        if version == 1:
            upgrade_schedule_table(db)
        elif version == 0 and db.scalar(select(User.id).limit(1)) is None:
            add_initial_data(db)
        if version < 2:
            db.execute(text("PRAGMA user_version = 2"))
        db.commit()

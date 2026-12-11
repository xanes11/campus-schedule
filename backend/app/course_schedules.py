"""Начальные расписания КСиПО по таблицам КазАТУ за первый семестр 2026/27."""

import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Group, ScheduleItem, Subject, User
from .schemas import ScheduleInput
from .security import passwords
from .services import check_availability

PERSONAL_GROUP = "КИ 24-12"
GROUP_COURSES = {"ИС 25-16": 2, "КИ 26-15": 1, PERSONAL_GROUP: 3}

SUBJECTS = {
    "culture": "Культурология и психология",
    "history": "История Казахстана",
    "language": "Казахский (русский) язык",
    "foreign": "Иностранный язык",
    "ict": "Информационно-коммуникационные технологии",
    "math": "Математические основы информационных технологий",
    "sport": "Физическая культура",
    "philosophy": "Философия",
    "coding": "Технология программирования",
    "os": "Операционные системы",
    "csharp": "Объектно-ориентированное программирование на C#",
    "algorithms": "Алгоритмы и структуры данных",
}

INSTRUCTORS = {
    "kurmanova": "Курманова А.С.",
    "alpysbaeva": "Алпысбаева Г.А.",
    "nurzhanova": "Нуржанова А.С.",
    "milovanova": "Милованова Н.В.",
    "serikbaeva": "Серикбаева А.Б.",
    "kultanbaeva": "Култанбаева Н.К.",
    "sabirova": "Сабирова Ж.М.",
    "alimzhanova": "Алимжанова Б.Е.",
    "askarova": "Аскарова А.Ж.",
    "sport": "Кафедра физической культуры",
    "kaparova": "Капарова Д.Д.",
    "abekenov": "Абекенов Д.",
    "toleuova": "Толеуова С.Х.",
    "kaulanova": "Кауланова С.А.",
    "sql": "Кубегенова А.Д.",
    "amanova": "Аманова Ф.Ж.",
    "kurmankulova": "Курманкулова Г.Е.",
    "satbaev": "Сатбаев Д.К.",
}

# Внутри дня указаны начало, конец, дисциплина, тип, преподаватель, аудитория и подгруппа.
# Для дистанционных занятий аудитория равна None.
FIRST_YEAR = {
    1: [
        ("08:00", "09:50", "culture", "practice", "kurmanova", "2505", None),
        ("12:00", "13:50", "history", "practice", "alpysbaeva", "2505", None),
        ("17:00", "18:50", "language", "practice", "nurzhanova", None, None),
        ("19:00", "19:50", "foreign", "practice", "milovanova", None, None),
        ("20:00", "20:50", "ict", "lecture", "serikbaeva", None, None),
    ],
    2: [
        ("12:00", "12:50", "ict", "lecture", "serikbaeva", None, None),
        ("14:00", "14:50", "language", "practice", "kultanbaeva", None, None),
    ],
    3: [
        ("08:00", "09:50", "ict", "lab", "sabirova", "2508", "Б"),
        ("10:00", "11:50", "foreign", "practice", "alimzhanova", "2616", None),
        ("14:00", "15:50", "math", "practice", "askarova", "2401", None),
        ("16:00", "16:50", "math", "lecture", "askarova", "1227", None),
        ("20:00", "20:50", "culture", "lecture", "kurmanova", None, None),
    ],
    4: [
        ("08:00", "09:50", "ict", "lab", "sabirova", "2520", "А"),
        ("10:00", "11:50", "language", "practice", "kultanbaeva", "2203", None),
        ("14:00", "14:50", "history", "lecture", "alpysbaeva", None, None),
    ],
    5: [
        ("12:00", "13:50", "sport", "practice", "sport", "Сарыарка, ул. Потанина, 16/1", None),
        ("16:00", "17:50", "history", "practice", "alpysbaeva", "2505", None),
    ],
}

# Учебный вариант для ИС по сетке занятий второго курса 06-057-25-16.
SECOND_YEAR = {
    1: [
        ("16:00", "17:50", "philosophy", "practice", "kaparova", "2419", None),
        ("18:00", "20:50", "coding", "lab", "abekenov", "2514", "А"),
    ],
    2: [
        ("08:00", "08:50", "philosophy", "lecture", "kaparova", "1227", None),
        ("09:00", "09:50", "os", "lecture", "toleuova", "1221", None),
        ("10:00", "11:50", "csharp", "lab", "abekenov", "2510", "Б"),
    ],
    3: [
        ("11:00", "13:50", "algorithms", "lab", "kaulanova", "2510", "А"),
        ("14:00", "14:50", "csharp", "lecture", "sql", "2414А", None),
        ("16:00", "18:50", "csharp", "lab", "abekenov", "2511", "А"),
        ("19:00", "19:50", "csharp", "lab", "abekenov", "2511", "Б"),
    ],
    4: [
        ("11:00", "11:50", "algorithms", "lecture", "amanova", "1431", None),
        ("14:00", "14:50", "coding", "lecture", "kurmankulova", None, None),
    ],
    5: [
        ("16:00", "17:50", "sport", "practice", "satbaev", "Спортзал", None),
        ("18:00", "19:50", "os", "lab", "toleuova", "2510", "А"),
    ],
}


def add_course_schedules(db: Session, groups: dict[str, Group]) -> None:
    subjects = {subject.name: subject for subject in db.scalars(select(Subject))}
    for name in SUBJECTS.values():
        if name not in subjects:
            subjects[name] = Subject(name=name, description="")
            db.add(subjects[name])

    teachers = {
        teacher.full_name: teacher
        for teacher in db.scalars(select(User).where(User.role == "teacher"))
    }
    for key, name in INSTRUCTORS.items():
        if name not in teachers:
            teachers[name] = User(
                email=f"{key}@schedule.local", full_name=name, role="teacher",
                password_hash=passwords.hash(secrets.token_urlsafe(24)),
            )
            db.add(teachers[name])
    db.flush()

    for group_name, week in (("КИ 26-15", FIRST_YEAR), ("ИС 25-16", SECOND_YEAR)):
        for day, lessons in week.items():
            for number, lesson in enumerate(lessons, start=1):
                start, end, subject, kind, teacher, room, stream = lesson
                data = ScheduleInput(
                    group_id=groups[group_name].id, day_of_week=day, pair_number=number,
                    start_time=start, end_time=end, lesson_type=kind, room=room, online=room is None,
                    subject_id=subjects[SUBJECTS[subject]].id,
                    teacher_id=teachers[INSTRUCTORS[teacher]].id,
                    stream=f"Подгруппа {stream}" if stream else None,
                )
                check_availability(db, data, None)
                db.add(ScheduleItem(**data.model_dump()))

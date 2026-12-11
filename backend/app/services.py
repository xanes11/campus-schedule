from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import Group, ScheduleItem, Subject, User
from .schemas import ScheduleInput


def find(db: Session, model, item_id: int):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(404, "Запись не найдена")
    return item


def commit(db: Session, conflict_message: str) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, conflict_message) from None


def apply_values(item, values: dict) -> None:
    for key, value in values.items():
        setattr(item, key, value)


def save_lesson(db: Session, data: ScheduleInput, item: ScheduleItem | None = None) -> ScheduleItem:
    if db.get(Group, data.group_id) is None:
        raise HTTPException(400, "Выберите существующую учебную группу")
    if db.get(Subject, data.subject_id) is None:
        raise HTTPException(400, "Выберите существующую дисциплину")
    if data.lesson_type != "event":
        check_availability(db, data, item)
    if item is None:
        item = ScheduleItem(**data.model_dump())
        db.add(item)
    else:
        apply_values(item, data.model_dump())
    commit(db, "Не удалось сохранить занятие. Проверьте номер пары и связанные записи")
    db.refresh(item)
    return item


def check_availability(db: Session, data: ScheduleInput, item: ScheduleItem | None) -> None:
    teacher = db.get(User, data.teacher_id)
    if teacher is None or teacher.role != "teacher":
        raise HTTPException(400, "Выберите пользователя с ролью преподавателя")

    same_day = select(ScheduleItem).where(ScheduleItem.day_of_week == data.day_of_week)
    if item is not None:
        same_day = same_day.where(ScheduleItem.id != item.id)
    overlaps = same_day.where(
        ScheduleItem.start_time < data.end_time,
        ScheduleItem.end_time > data.start_time,
        or_(
            ScheduleItem.group_id == data.group_id,
            ScheduleItem.teacher_id == data.teacher_id,
            ScheduleItem.room == data.room if data.room else False,
        ),
    ).order_by(ScheduleItem.start_time, ScheduleItem.id)
    conflict = db.scalars(overlaps.limit(1)).first()
    if conflict is not None:
        resources = []
        if conflict.group_id == data.group_id:
            resources.append(f"группа {conflict.group.name}")
        if conflict.teacher_id == data.teacher_id:
            resources.append(f"преподаватель {conflict.teacher.full_name}")
        if data.room and conflict.room == data.room:
            resources.append(f"аудитория {conflict.room}")
        interval = f"{conflict.start_time:%H:%M}–{conflict.end_time:%H:%M}"
        raise HTTPException(400, f"В {interval} уже заняты: {', '.join(resources)}.")

    slot = same_day.where(
        ScheduleItem.group_id == data.group_id, ScheduleItem.pair_number == data.pair_number
    )
    if db.scalars(slot.limit(1)).first() is not None:
        raise HTTPException(400, "У этой группы уже есть пара с таким номером в выбранный день")

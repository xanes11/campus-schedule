from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from .catalogs import RecordId
from .db import begin_write
from .models import ScheduleItem
from .schemas import Message, ScheduleDetail, ScheduleInput, ScheduleOut, normalize_room
from .security import Admin, CurrentUser, DB
from .services import commit, find, save_lesson

router = APIRouter(prefix="/schedule", tags=["Расписание"])
FilterId = Annotated[int, Query(gt=0, le=2**63 - 1)]


@router.get("", response_model=list[ScheduleOut])
def list_schedule(
    db: DB, _user: CurrentUser, online: bool | None = None, group_id: FilterId | None = None,
    teacher_id: FilterId | None = None, day_of_week: Annotated[int, Query(ge=1, le=6)] | None = None,
    room: Annotated[str, Query(max_length=32)] | None = None,
):
    query = select(ScheduleItem).order_by(
        ScheduleItem.day_of_week, ScheduleItem.start_time, ScheduleItem.pair_number, ScheduleItem.id
    )
    if group_id is not None:
        query = query.where(ScheduleItem.group_id == group_id)
    if teacher_id is not None:
        query = query.where(ScheduleItem.teacher_id == teacher_id)
    if day_of_week is not None:
        query = query.where(ScheduleItem.day_of_week == day_of_week)
    if online is not None:
        query = query.where(ScheduleItem.online == online)
    if room is not None:
        if not normalize_room(room):
            raise HTTPException(400, "Введите номер аудитории")
        if normalize_room(room) == "ОНЛАЙН":
            query = query.where(ScheduleItem.online.is_(True))
        else:
            query = query.where(ScheduleItem.room == normalize_room(room))
    return db.scalars(query).all()


@router.get("/{item_id}", response_model=ScheduleDetail)
def get_lesson(item_id: RecordId, db: DB, user: CurrentUser):
    item = find(db, ScheduleItem, item_id)
    if user.role == "admin" or user.group_id == item.group_id or user.id == item.teacher_id:
        return item
    return ScheduleOut.model_validate(item).model_dump()


@router.post("", status_code=201, response_model=ScheduleOut)
def create_lesson(data: ScheduleInput, db: DB, _admin: Admin):
    begin_write(db)
    return save_lesson(db, data)


@router.put("/{item_id}", response_model=ScheduleOut)
def update_lesson(item_id: RecordId, data: ScheduleInput, db: DB, _admin: Admin):
    begin_write(db)
    return save_lesson(db, data, find(db, ScheduleItem, item_id))


@router.delete("/{item_id}", response_model=Message)
def delete_lesson(item_id: RecordId, db: DB, _admin: Admin):
    begin_write(db)
    db.delete(find(db, ScheduleItem, item_id))
    commit(db, "Не удалось удалить пару")
    return Message(detail="Пара удалена")

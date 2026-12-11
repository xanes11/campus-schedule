from typing import Annotated

from fastapi import APIRouter, Path
from sqlalchemy import select

from .db import begin_write
from .models import Group, Subject
from .schemas import GroupInput, GroupOut, Message, SubjectInput, SubjectOut
from .security import Admin, CurrentUser, DB
from .services import apply_values, commit, find

router = APIRouter()
RecordId = Annotated[int, Path(gt=0, le=2**63 - 1)]


def save_catalog_record(db, model, data, item_id=None):
    values = data.model_dump()
    if item_id is None:
        item = model(**values)
        db.add(item)
    else:
        item = find(db, model, item_id)
        apply_values(item, values)
    commit(db, "Запись с таким названием уже существует")
    return item


@router.get("/groups", response_model=list[GroupOut], tags=["Группы"])
def list_groups(db: DB, _user: CurrentUser):
    return db.scalars(select(Group).order_by(Group.name)).all()


@router.get("/groups/{item_id}", response_model=GroupOut, tags=["Группы"])
def get_group(item_id: RecordId, db: DB, _user: CurrentUser):
    return find(db, Group, item_id)


@router.post("/groups", response_model=GroupOut, status_code=201, tags=["Группы"])
def create_group(data: GroupInput, db: DB, _admin: Admin):
    begin_write(db)
    return save_catalog_record(db, Group, data)


@router.put("/groups/{item_id}", response_model=GroupOut, tags=["Группы"])
def update_group(item_id: RecordId, data: GroupInput, db: DB, _admin: Admin):
    begin_write(db)
    return save_catalog_record(db, Group, data, item_id)


@router.delete("/groups/{item_id}", response_model=Message, tags=["Группы"])
def delete_group(item_id: RecordId, db: DB, _admin: Admin):
    begin_write(db)
    db.delete(find(db, Group, item_id))
    commit(db, "Группа используется в расписании или привязана к студентам")
    return Message(detail="Группа удалена")


@router.get("/subjects", response_model=list[SubjectOut], tags=["Дисциплины"])
def list_subjects(db: DB, _user: CurrentUser):
    return db.scalars(select(Subject).order_by(Subject.name)).all()


@router.get("/subjects/{item_id}", response_model=SubjectOut, tags=["Дисциплины"])
def get_subject(item_id: RecordId, db: DB, _user: CurrentUser):
    return find(db, Subject, item_id)


@router.post("/subjects", response_model=SubjectOut, status_code=201, tags=["Дисциплины"])
def create_subject(data: SubjectInput, db: DB, _admin: Admin):
    begin_write(db)
    return save_catalog_record(db, Subject, data)


@router.put("/subjects/{item_id}", response_model=SubjectOut, tags=["Дисциплины"])
def update_subject(item_id: RecordId, data: SubjectInput, db: DB, _admin: Admin):
    begin_write(db)
    return save_catalog_record(db, Subject, data, item_id)


@router.delete("/subjects/{item_id}", response_model=Message, tags=["Дисциплины"])
def delete_subject(item_id: RecordId, db: DB, _admin: Admin):
    begin_write(db)
    db.delete(find(db, Subject, item_id))
    commit(db, "Дисциплина используется в расписании")
    return Message(detail="Дисциплина удалена")

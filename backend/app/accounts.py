from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from .catalogs import RecordId
from .db import begin_write
from .models import Group, ScheduleItem, User
from .schemas import Message, PersonOut, UserCreate, UserOut, UserUpdate
from .security import Admin, CurrentUser, DB, passwords
from .services import apply_values, commit, find

router = APIRouter(tags=["Пользователи"])


@router.get("/teachers", response_model=list[PersonOut])
def teachers(db: DB, _user: CurrentUser):
    return db.scalars(select(User).where(User.role == "teacher").order_by(User.full_name)).all()


@router.get("/users", response_model=list[UserOut])
def list_users(db: DB, _admin: Admin):
    return db.scalars(select(User).order_by(User.id)).all()


@router.get("/users/{item_id}", response_model=UserOut)
def get_user(item_id: RecordId, db: DB, _admin: Admin):
    return find(db, User, item_id)


def check_group(db, group_id: int | None) -> None:
    if group_id is not None and db.get(Group, group_id) is None:
        raise HTTPException(400, "Учебная группа не найдена")


@router.post("/users", response_model=UserOut, status_code=201)
def create_user(data: UserCreate, db: DB, _admin: Admin):
    password_hash = passwords.hash(data.password)
    begin_write(db)
    check_group(db, data.group_id)
    user = User(**data.model_dump(exclude={"password"}), password_hash=password_hash)
    db.add(user)
    commit(db, "Этот email уже зарегистрирован")
    return user


@router.put("/users/{item_id}", response_model=UserOut)
def update_user(item_id: RecordId, data: UserUpdate, db: DB, admin: Admin):
    password_hash = passwords.hash(data.password) if data.password is not None else None
    begin_write(db)
    user = find(db, User, item_id)
    check_group(db, data.group_id)
    if user.id == admin.id and data.role != "admin":
        raise HTTPException(400, "Нельзя изменить роль собственного аккаунта администратора")
    if user.role == "teacher" and data.role != "teacher":
        has_lessons = db.scalar(select(ScheduleItem.id).where(ScheduleItem.teacher_id == user.id).limit(1))
        if has_lessons is not None:
            raise HTTPException(400, "Сначала переназначьте занятия преподавателя")
    apply_values(user, data.model_dump(exclude={"password"}))
    if password_hash is not None:
        user.password_hash = password_hash
    commit(db, "Этот email уже зарегистрирован")
    return user


@router.delete("/users/{item_id}", response_model=Message)
def delete_user(item_id: RecordId, db: DB, admin: Admin):
    begin_write(db)
    user = find(db, User, item_id)
    if user.id == admin.id:
        raise HTTPException(400, "Нельзя удалить собственный аккаунт администратора")
    db.delete(user)
    commit(db, "Пользователь указан в расписании. Сначала переназначьте занятия")
    return Message(detail="Пользователь удалён")

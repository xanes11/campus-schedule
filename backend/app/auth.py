from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import ValidationError
from sqlalchemy import select

from .db import begin_write
from .models import Group, User
from .schemas import GroupOption, Registration, Token, UserOut, normalize_email
from .security import CurrentUser, DB, make_token, passwords, unauthorized
from .services import commit

router = APIRouter(prefix="/auth", tags=["Авторизация"])


@router.get("/groups", response_model=list[GroupOption])
def registration_groups(db: DB):
    return db.scalars(select(Group).order_by(Group.name)).all()


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: Registration, db: DB):
    password_hash = passwords.hash(data.password)
    begin_write(db)
    if db.get(Group, data.group_id) is None:
        raise HTTPException(400, "Выберите существующую учебную группу")
    user = User(
        email=data.email, full_name=data.full_name, role="student",
        group_id=data.group_id, password_hash=password_hash,
    )
    db.add(user)
    commit(db, "Этот email уже зарегистрирован")
    return user


@router.post("/login", response_model=Token, responses={401: {"description": "Неверные данные входа"}})
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DB):
    error = unauthorized("Неверный email или пароль")
    try:
        email = normalize_email(form.username.strip())
    except ValidationError:
        raise error from None
    user = db.scalar(select(User).where(User.email == email))
    raw_password = form.password
    if len(raw_password.encode("utf-8")) > 72 or "\x00" in raw_password:
        raise error
    if user is None:
        passwords.dummy_verify()
        raise error
    if not passwords.verify(raw_password, user.password_hash):
        raise error
    return Token(access_token=make_token(user))


@router.get("/me", response_model=UserOut)
def profile(user: CurrentUser):
    return user

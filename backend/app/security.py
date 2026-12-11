import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from .db import DATA_DIR, get_db
from .models import User

ALGORITHM = "HS256"
TOKEN_LIFETIME = timedelta(hours=8)
passwords = CryptContext(schemes=["bcrypt"], bcrypt__truncate_error=True)
oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)
DB = Annotated[Session, Depends(get_db)]


def initialize_secret() -> None:
    global jwt_secret
    jwt_secret = os.getenv("SCHEDULE_JWT_SECRET") or ""
    if jwt_secret:
        if len(jwt_secret.encode("utf-8")) < 32:
            raise RuntimeError("SCHEDULE_JWT_SECRET должен содержать минимум 32 байта")
        return
    path = DATA_DIR / ".jwt-secret"
    if not path.exists():
        path.write_text(secrets.token_urlsafe(48), encoding="ascii")
    jwt_secret = path.read_text(encoding="ascii").strip()


def make_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": now + TOKEN_LIFETIME},
        jwt_secret,
        algorithm=ALGORITHM,
    )


def unauthorized(detail: str = "Войдите в аккаунт или обновите сеанс") -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def current_user(db: DB, token: Annotated[str | None, Depends(oauth2)]) -> User:
    if not token:
        raise unauthorized()
    try:
        payload = jwt.decode(
            token, jwt_secret, algorithms=[ALGORITHM], options={"require": ["sub", "iat", "exp"]}
        )
        user_id = int(payload["sub"])
        if not 0 < user_id <= 2**63 - 1:
            raise ValueError
    except (jwt.InvalidTokenError, ValueError):
        raise unauthorized() from None
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized()
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Действие доступно только администратору")
    return user


Admin = Annotated[User, Depends(require_admin)]

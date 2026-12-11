import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import accounts, auth, catalogs, schedule
from .schemas import Message
from .seed import initialize_database


@asynccontextmanager
async def lifespan(_app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title="Кампус — расписание занятий",
    description="В форме Authorize введите email в поле username и пароль тестового аккаунта.",
    version="1.0.0",
    lifespan=lifespan,
    responses={400: {"model": Message}, "4XX": {"model": Message}},
)

default_origins = ",".join(
    f"http://{host}:{port}" for host in ("127.0.0.1", "localhost") for port in (5173, 4173)
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv("SCHEDULE_ORIGINS", default_origins).split(",")],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

FIELD_NAMES = {
    "day_of_week": "День недели", "pair_number": "Номер пары", "start_time": "Начало",
    "end_time": "Окончание", "room": "Аудитория", "lesson_type": "Тип занятия",
    "group_id": "Группа", "subject_id": "Дисциплина", "teacher_id": "Преподаватель",
    "item_id": "ID записи", "email": "Email", "username": "Email", "password": "Пароль",
    "name": "Название", "full_name": "ФИО", "faculty": "Факультет", "course": "Курс",
    "role": "Роль", "description": "Описание", "stream": "Учебный поток", "online": "Формат",
    "meeting_url": "Ссылка Zoom", "meeting_id": "Идентификатор конференции", "meeting_code": "Код доступа",
}


@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, exc: RequestValidationError):
    issues = []
    for error in exc.errors():
        error_type = error["type"]
        field = str(error["loc"][-1])
        label = FIELD_NAMES.get(field, field)
        if error_type == "json_invalid":
            issues.append("Проверьте формат JSON")
        elif error_type == "extra_forbidden":
            issues.append(f"Неизвестное поле «{field}»")
        elif field == "email":
            issues.append("Укажите корректный email")
        elif error_type == "value_error":
            issues.append(error["msg"].removeprefix("Value error, "))
        elif error_type == "missing":
            issues.append(f"Заполните поле «{label}»")
        else:
            issues.append(f"Проверьте значение поля «{label}»")
    return JSONResponse(status_code=400, content={"detail": ". ".join(dict.fromkeys(issues))})


@app.get("/api/health", tags=["Состояние"])
def health():
    return {"status": "ok"}


for router in (auth.router, accounts.router, catalogs.router, schedule.router):
    app.include_router(router, prefix="/api")

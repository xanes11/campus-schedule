import re
from datetime import time
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator, BaseModel, ConfigDict, EmailStr, Field, HttpUrl, StrictBool, StringConstraints, TypeAdapter,
    field_validator, model_validator,
)

Role = Literal["admin", "student", "teacher"]
LessonType = Literal["lecture", "practice", "lab", "event"]
PositiveId = Annotated[int, Field(strict=True, gt=0, le=2**63 - 1)]
Day = Annotated[int, Field(strict=True, ge=1, le=6)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Message(Output):
    detail: str


class GroupInput(Input):
    name: Annotated[str, StringConstraints(min_length=2, max_length=32)]
    faculty: Annotated[str, StringConstraints(min_length=2, max_length=100)]
    course: Annotated[int, Field(strict=True, ge=1, le=6)]


class GroupOut(GroupInput, Output):
    id: int


class GroupOption(Output):
    id: int
    name: str


class SubjectInput(Input):
    name: Annotated[str, StringConstraints(min_length=2, max_length=100)]
    description: Annotated[str, StringConstraints(max_length=500)] = ""


class SubjectOut(SubjectInput, Output):
    id: int


class PersonOut(Output):
    id: int
    full_name: str


email_adapter = TypeAdapter(EmailStr)
local_account = re.compile(r"[a-z0-9_+-]+(?:\.[a-z0-9_+-]+)*@schedule\.local")


def normalize_email(value: str) -> str:
    value = value.lower()
    if local_account.fullmatch(value) and len(value.split("@")[0]) <= 64:
        return value
    return email_adapter.validate_python(value).lower()


EmailAddress = Annotated[
    str, StringConstraints(max_length=254), AfterValidator(normalize_email),
    Field(json_schema_extra={"format": "email"}),
]


class UserOut(PersonOut):
    email: EmailAddress
    role: Role
    group_id: int | None


class AccountInput(Input):
    email: EmailAddress
    full_name: Annotated[str, StringConstraints(min_length=2, max_length=120)]
    group_id: PositiveId | None = None

    @field_validator("full_name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = " ".join(value.split())
        if len(value) < 2:
            raise ValueError("Укажите ФИО длиной от 2 символов")
        return value


def validate_password(value: str) -> str:
    if len(value.encode("utf-8")) > 72 or "\x00" in value or not value.strip():
        raise ValueError("Пароль должен содержать от 8 символов и занимать не более 72 байт")
    return value


Password = Annotated[
    str, StringConstraints(min_length=8, max_length=72, strip_whitespace=False),
    AfterValidator(validate_password),
]


class UserInput(AccountInput):
    role: Role = "student"

    @model_validator(mode="after")
    def validate_group(self) -> Self:
        if self.role == "student" and self.group_id is None:
            raise ValueError("Для студента выберите учебную группу")
        if self.role != "student" and self.group_id is not None:
            raise ValueError("Группа доступна только для роли «Студент»")
        return self


class UserCreate(UserInput):
    password: Password


class UserUpdate(UserInput):
    password: Password | None = None


class Registration(AccountInput):
    group_id: PositiveId
    password: Password


class Token(Output):
    access_token: str
    token_type: Literal["bearer"] = "bearer"


def normalize_room(value: str) -> str:
    return " ".join(value.split()).upper()


class ScheduleInput(Input):
    day_of_week: Day
    pair_number: Annotated[int, Field(strict=True, ge=1, le=12)] | None = None
    start_time: time | None = None
    end_time: time | None = None
    room: Annotated[str, StringConstraints(min_length=1, max_length=32)] | None = None
    lesson_type: LessonType
    group_id: PositiveId
    subject_id: PositiveId
    teacher_id: PositiveId | None = None
    stream: Annotated[str, StringConstraints(min_length=1, max_length=64)] | None = None
    online: StrictBool = False
    meeting_url: Annotated[str, StringConstraints(min_length=1, max_length=2048)] | None = None
    meeting_id: Annotated[str, StringConstraints(pattern=r"^[0-9]{9,11}$")] | None = None
    meeting_code: Annotated[str, StringConstraints(min_length=1, max_length=32)] | None = None

    @field_validator("meeting_url")
    @classmethod
    def zoom_link(cls, value: str | None) -> str | None:
        if value is None:
            return None
        url = HttpUrl(value)
        host = url.host or ""
        if (url.scheme != "https" or url.username or url.password
                or not any(host == domain or host.endswith("." + domain) for domain in ("zoom.us", "zoom.com"))):
            raise ValueError("Укажите защищённую ссылку Zoom")
        return str(url)

    @field_validator("start_time", "end_time", mode="before")
    @classmethod
    def validate_time(cls, value: object) -> object:
        if value is None:
            return None
        if not isinstance(value, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9](?::00)?", value):
            raise ValueError("Укажите время в формате ЧЧ:ММ")
        return value

    @field_validator("room", mode="before")
    @classmethod
    def clean_room(cls, value: object) -> object:
        return normalize_room(value) if isinstance(value, str) else value

    @model_validator(mode="after")
    def validate_interval(self) -> Self:
        if not self.online and any((self.meeting_url, self.meeting_id, self.meeting_code)):
            raise ValueError("Данные Zoom доступны только для онлайн-занятий")
        fields = (self.pair_number, self.start_time, self.end_time, self.teacher_id)
        if self.lesson_type == "event":
            if self.online or self.room or self.stream or any(value is not None for value in fields):
                raise ValueError("Для события без времени укажите только день, группу и дисциплину")
            return self
        if any(value is None for value in fields):
            raise ValueError("Укажите номер пары, преподавателя и время начала и окончания")
        if self.online and self.room:
            raise ValueError("У онлайн-занятия нет аудитории")
        if not self.online and not self.room:
            raise ValueError("Укажите аудиторию или выберите онлайн-формат")
        if self.start_time >= self.end_time:
            raise ValueError("Время окончания должно быть позже времени начала")
        return self


class ScheduleOut(Output):
    id: int
    day_of_week: int
    pair_number: int | None
    start_time: time | None
    end_time: time | None
    room: str | None
    online: bool
    stream: str | None
    lesson_type: LessonType
    group_id: int
    subject_id: int
    teacher_id: int | None
    group: GroupOut
    subject: SubjectOut
    teacher: PersonOut | None


class ScheduleDetail(ScheduleOut):
    meeting_url: str | None = None
    meeting_id: str | None = None
    meeting_code: str | None = None

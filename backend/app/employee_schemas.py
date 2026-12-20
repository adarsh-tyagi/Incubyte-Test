from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    ),
]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Profile(Input):
    name: Label
    email: Email
    country: Label
    department: Label
    job_title: Label
    level: Label


class EmployeeCreate(Profile):
    code: Annotated[
        str,
        StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[a-zA-Z0-9_-]{1,32}$"),
    ]
    joining_date: date
    annual_salary: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    currency: Annotated[
        str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]{3}$")
    ]

    @model_validator(mode="after")
    def valid_date(self) -> Self:
        if self.joining_date > datetime.now(UTC).date():
            raise ValueError("Joining date cannot be in the future")
        return self


class ProfileUpdate(Input):
    name: Label | None = None
    email: Email | None = None
    country: Label | None = None
    department: Label | None = None
    job_title: Label | None = None
    level: Label | None = None

    @model_validator(mode="after")
    def valid_patch(self) -> Self:
        if not self.model_fields_set or any(
            getattr(self, key) is None for key in self.model_fields_set
        ):
            raise ValueError("Supply at least one profile field and omit unchanged fields")
        return self


class StatusUpdate(Input):
    is_active: bool = Field(strict=True)


class EmployeeView(Profile):
    current_salary_id: int
    id: int
    code: str
    joining_date: date
    is_active: bool
    currency: str
    annual_salary: Decimal
    salary_usd: Decimal
    rate_date: date


class DirectoryQuery(Input):
    search: Label | None = None
    country: Label | None = None
    department: Label | None = None
    job_title: Label | None = None
    level: Label | None = None
    is_active: bool | None = None
    min_salary_usd: Decimal | None = Field(default=None, ge=0)
    max_salary_usd: Decimal | None = Field(default=None, ge=0)
    sort_by: Literal[
        "code",
        "name",
        "email",
        "country",
        "department",
        "job_title",
        "level",
        "is_active",
        "joining_date",
        "salary_usd",
    ] = "name"
    direction: Literal["asc", "desc"] = "asc"
    page: int = Field(default=1, ge=1, le=1000000)
    page_size: int = Field(default=25, ge=1, le=100)


class DirectoryPage(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[EmployeeView]

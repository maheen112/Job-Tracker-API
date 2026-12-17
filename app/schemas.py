from pydantic import BaseModel, ConfigDict, Field, EmailStr
from datetime import datetime, date
from typing import Literal


class UserCreate(BaseModel):
    email: EmailStr = Field(..., description='Enter an Email')
    password: str = Field(
        ...,
        min_length=8,
        max_length=12,
        description='Enter a password within 8 characters',
    )


class UserRead(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str


class CompanyCreate(BaseModel):
    name: str
    website: str | None = None
    notes: str | None = None


class CompanyRead(BaseModel):
    id: int
    name: str
    website: str | None = None
    notes: str | None = None

    model_config = ConfigDict(from_attributes=True)


class ApplicationCreate(BaseModel):
    company_id: int
    role_title: str
    status: Literal[
        "saved", "applied", "interview", "offer", "rejected"
    ] = "saved"
    source: str | None = None
    job_url: str | None = None
    salary_range: str | None = None
    notes: str | None = None
    deadline: date | None = None
    applied_at: datetime | None = None


class ApplicationRead(BaseModel):
    id: int
    company_id: int
    role_title: str
    status: str
    source: str | None = None
    job_url: str | None = None
    salary_range: str | None = None
    notes: str | None = None
    deadline: date | None = None
    applied_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ApplicationUpdate(BaseModel):
    role_title: str | None = None
    status: Literal[
        "saved", "applied", "interview", "offer", "rejected"
    ] | None = None
    source: str | None = None
    job_url: str | None = None
    salary_range: str | None = None
    notes: str | None = None
    deadline: date | None = None
    applied_at: datetime | None = None


class AnalyticsSummary(BaseModel):
    total: int
    by_status: dict[str, int]


class WeeklyCount(BaseModel):
    week: int
    total: int
from pydantic import BaseModel, ConfigDict, Field, EmailStr
from datetime import datetime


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

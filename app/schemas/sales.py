import uuid
from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field, field_validator, model_validator

from app.schemas.common import APIModel

SaleStatus = Literal["active", "inactive", "terminated"]


class SaleCreate(APIModel):
    name: str = Field(min_length=1, max_length=150)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=30)
    area: str | None = Field(default=None, max_length=100)
    experience_years: int | None = Field(default=None, ge=0, le=70)
    role: str | None = Field(default=None, max_length=50)
    gender: str | None = Field(default=None, max_length=30)
    status: Literal["active", "inactive"] = "active"

    @field_validator("name", "phone", "area", "role", "gender")
    @classmethod
    def strip_strings(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).lower()


class SaleUpdate(APIModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    area: str | None = Field(default=None, max_length=100)
    experience_years: int | None = Field(default=None, ge=0, le=70)
    role: str | None = Field(default=None, max_length=50)
    gender: str | None = Field(default=None, max_length=30)

    @field_validator("name", "phone", "area", "role", "gender")
    @classmethod
    def strip_strings(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        return str(value).lower() if value is not None else None


class SaleStatusChange(APIModel):
    status: SaleStatus
    replacement_sale_id: uuid.UUID | None = None

    @model_validator(mode="after")
    def validate_replacement(self) -> "SaleStatusChange":
        if self.status != "terminated" and self.replacement_sale_id is not None:
            raise ValueError("replacement_sale_id is only valid when terminating a Sale")
        return self


class SaleResponse(APIModel):
    id: uuid.UUID
    name: str
    email: str
    phone: str | None
    area: str | None
    experience_years: int | None
    role: str | None
    gender: str | None
    status: SaleStatus
    created_at: datetime
    updated_at: datetime

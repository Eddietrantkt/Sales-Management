import uuid
from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field, field_validator, model_validator

from app.schemas.common import APIModel

ContactRole = Literal["owner", "director", "supervisor", "manager", "other"]
ContactStatus = Literal["active", "inactive"]


class ContactCreate(APIModel):
    name: str = Field(min_length=1, max_length=150)
    role: ContactRole = "manager"
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    gender: str | None = Field(default=None, max_length=30)
    is_primary: bool = False
    status: ContactStatus = "active"

    @field_validator("name", "phone", "gender")
    @classmethod
    def strip_strings(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        return str(value).lower() if value is not None else None

    @model_validator(mode="after")
    def require_contact_method(self) -> "ContactCreate":
        if not self.email and not self.phone:
            raise ValueError("email or phone is required")
        if self.is_primary and self.status != "active":
            raise ValueError("primary contact must be active")
        return self


class ContactUpdate(APIModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    role: ContactRole | None = None
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    gender: str | None = Field(default=None, max_length=30)

    @field_validator("name", "phone", "gender")
    @classmethod
    def strip_strings(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class ContactResponse(APIModel):
    id: uuid.UUID
    dealer_id: uuid.UUID
    name: str
    role: ContactRole
    email: str | None
    phone: str | None
    gender: str | None
    is_primary: bool
    status: ContactStatus
    created_at: datetime
    updated_at: datetime

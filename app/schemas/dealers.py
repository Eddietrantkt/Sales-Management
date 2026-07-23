import uuid
from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field, field_validator, model_validator

from app.schemas.common import APIModel
from app.schemas.contacts import ContactCreate, ContactResponse

DealerStatus = Literal["active", "inactive", "suspended"]


class DealerCreate(APIModel):
    sale_id: uuid.UUID
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = None
    postcode: str | None = Field(default=None, max_length=20)
    status: DealerStatus = "active"
    primary_contact: ContactCreate | None = None

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("name", "phone", "address", "postcode")
    @classmethod
    def strip_strings(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        return str(value).lower() if value is not None else None

    @model_validator(mode="after")
    def require_primary_for_active_dealer(self) -> "DealerCreate":
        if self.status == "active" and self.primary_contact is None:
            raise ValueError("active Dealer requires primary_contact")
        if self.primary_contact is not None:
            self.primary_contact.is_primary = True
            self.primary_contact.status = "active"
        return self


class DealerUpdate(APIModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = None
    postcode: str | None = Field(default=None, max_length=20)

    @field_validator("name", "phone", "address", "postcode")
    @classmethod
    def strip_strings(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class DealerReassign(APIModel):
    sale_id: uuid.UUID


class DealerStatusChange(APIModel):
    status: DealerStatus


class DealerResponse(APIModel):
    id: uuid.UUID
    sale_id: uuid.UUID
    code: str
    name: str
    email: str | None
    phone: str | None
    address: str | None
    postcode: str | None
    status: DealerStatus
    created_at: datetime
    updated_at: datetime


class DealerDetail(DealerResponse):
    contacts: list[ContactResponse]

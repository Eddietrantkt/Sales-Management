import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_contact_service, get_dealer_service
from app.schemas.common import Page
from app.schemas.contacts import ContactCreate, ContactResponse, ContactUpdate
from app.schemas.dealers import (
    DealerCreate,
    DealerDetail,
    DealerReassign,
    DealerResponse,
    DealerStatus,
    DealerStatusChange,
    DealerUpdate,
)
from app.services.contact_service import DealerContactService
from app.services.dealer_service import DealerService

router = APIRouter(prefix="/dealers", tags=["dealers"])


@router.post("", response_model=DealerResponse, status_code=status.HTTP_201_CREATED)
async def create_dealer(
    payload: DealerCreate, service: Annotated[DealerService, Depends(get_dealer_service)]
):
    return await service.create(payload)


@router.get("", response_model=Page[DealerResponse])
async def list_dealers(
    service: Annotated[DealerService, Depends(get_dealer_service)],
    sale_id: uuid.UUID | None = None,
    dealer_status: Annotated[DealerStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await service.list(sale_id=sale_id, status=dealer_status, limit=limit, offset=offset)


@router.get("/{dealer_id}", response_model=DealerDetail)
async def get_dealer(
    dealer_id: uuid.UUID, service: Annotated[DealerService, Depends(get_dealer_service)]
):
    return await service.get(dealer_id, with_contacts=True)


@router.patch("/{dealer_id}", response_model=DealerResponse)
async def update_dealer(
    dealer_id: uuid.UUID,
    payload: DealerUpdate,
    service: Annotated[DealerService, Depends(get_dealer_service)],
):
    return await service.update(dealer_id, payload)


@router.post("/{dealer_id}/reassign", response_model=DealerResponse)
async def reassign_dealer(
    dealer_id: uuid.UUID,
    payload: DealerReassign,
    service: Annotated[DealerService, Depends(get_dealer_service)],
):
    return await service.reassign(dealer_id, payload)


@router.post("/{dealer_id}/status", response_model=DealerResponse)
async def change_dealer_status(
    dealer_id: uuid.UUID,
    payload: DealerStatusChange,
    service: Annotated[DealerService, Depends(get_dealer_service)],
):
    return await service.change_status(dealer_id, payload)


@router.post(
    "/{dealer_id}/contacts", response_model=ContactResponse, status_code=status.HTTP_201_CREATED
)
async def create_contact(
    dealer_id: uuid.UUID,
    payload: ContactCreate,
    service: Annotated[DealerContactService, Depends(get_contact_service)],
):
    return await service.create(dealer_id, payload)


@router.get("/{dealer_id}/contacts", response_model=list[ContactResponse])
async def list_contacts(
    dealer_id: uuid.UUID,
    service: Annotated[DealerContactService, Depends(get_contact_service)],
):
    return await service.list_by_dealer(dealer_id)


@router.patch("/{dealer_id}/contacts/{contact_id}", response_model=ContactResponse)
async def update_contact(
    dealer_id: uuid.UUID,
    contact_id: uuid.UUID,
    payload: ContactUpdate,
    service: Annotated[DealerContactService, Depends(get_contact_service)],
):
    return await service.update(dealer_id, contact_id, payload)


@router.post("/{dealer_id}/contacts/{contact_id}/primary", response_model=ContactResponse)
async def set_primary_contact(
    dealer_id: uuid.UUID,
    contact_id: uuid.UUID,
    service: Annotated[DealerContactService, Depends(get_contact_service)],
):
    return await service.set_primary(dealer_id, contact_id)


@router.post("/{dealer_id}/contacts/{contact_id}/deactivate", response_model=ContactResponse)
async def deactivate_contact(
    dealer_id: uuid.UUID,
    contact_id: uuid.UUID,
    service: Annotated[DealerContactService, Depends(get_contact_service)],
):
    return await service.deactivate(dealer_id, contact_id)

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_opportunity_service
from app.schemas.common import Page
from app.schemas.opportunities import (
    OpportunityCloseLost,
    OpportunityCloseWon,
    OpportunityCreate,
    OpportunityResponse,
    OpportunityStatus,
    OpportunityTransition,
    OpportunityUpdate,
)
from app.services.opportunities_crud_service import OpportunityCRUDService

router = APIRouter(prefix="/opportunities", tags=["opportunities"])


@router.post("", response_model=OpportunityResponse, status_code=status.HTTP_201_CREATED)
async def create_opportunity(
    payload: OpportunityCreate,
    service: Annotated[OpportunityCRUDService, Depends(get_opportunity_service)],
):
    return await service.create(payload)


@router.get("", response_model=Page[OpportunityResponse])
async def list_opportunities(
    service: Annotated[OpportunityCRUDService, Depends(get_opportunity_service)],
    dealer_id: uuid.UUID | None = None,
    sale_id: uuid.UUID | None = None,
    opportunity_status: Annotated[OpportunityStatus | None, Query(alias="status")] = None,
    expected_close_from: date | None = None,
    expected_close_to: date | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await service.list(
        dealer_id=dealer_id,
        sale_id=sale_id,
        status=opportunity_status,
        expected_close_from=expected_close_from,
        expected_close_to=expected_close_to,
        limit=limit,
        offset=offset,
    )


@router.get("/{opportunity_id}", response_model=OpportunityResponse)
async def get_opportunity(
    opportunity_id: uuid.UUID,
    service: Annotated[OpportunityCRUDService, Depends(get_opportunity_service)],
):
    return await service.get(opportunity_id)


@router.patch("/{opportunity_id}", response_model=OpportunityResponse)
async def update_opportunity(
    opportunity_id: uuid.UUID,
    payload: OpportunityUpdate,
    service: Annotated[OpportunityCRUDService, Depends(get_opportunity_service)],
):
    return await service.update(opportunity_id, payload)


@router.post("/{opportunity_id}/transition", response_model=OpportunityResponse)
async def transition_opportunity(
    opportunity_id: uuid.UUID,
    payload: OpportunityTransition,
    service: Annotated[OpportunityCRUDService, Depends(get_opportunity_service)],
):
    return await service.transition(opportunity_id, payload)


@router.post("/{opportunity_id}/close-won", response_model=OpportunityResponse)
async def close_opportunity_won(
    opportunity_id: uuid.UUID,
    payload: OpportunityCloseWon,
    service: Annotated[OpportunityCRUDService, Depends(get_opportunity_service)],
):
    return await service.close_won(opportunity_id, payload)


@router.post("/{opportunity_id}/close-lost", response_model=OpportunityResponse)
async def close_opportunity_lost(
    opportunity_id: uuid.UUID,
    payload: OpportunityCloseLost,
    service: Annotated[OpportunityCRUDService, Depends(get_opportunity_service)],
):
    return await service.close_lost(opportunity_id, payload)

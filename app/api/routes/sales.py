import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import get_sale_service
from app.schemas.common import Page
from app.schemas.sales import (
    SaleCreate,
    SaleResponse,
    SaleStatus,
    SaleStatusChange,
    SaleUpdate,
)
from app.services.sale_service import SaleService

router = APIRouter(prefix="/sales", tags=["sales"])


@router.post("", response_model=SaleResponse, status_code=status.HTTP_201_CREATED)
async def create_sale(
    payload: SaleCreate, service: Annotated[SaleService, Depends(get_sale_service)]
):
    return await service.create(payload)


@router.get("", response_model=Page[SaleResponse])
async def list_sales(
    service: Annotated[SaleService, Depends(get_sale_service)],
    sale_status: Annotated[SaleStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await service.list(status=sale_status, limit=limit, offset=offset)


@router.get("/{sale_id}", response_model=SaleResponse)
async def get_sale(sale_id: uuid.UUID, service: Annotated[SaleService, Depends(get_sale_service)]):
    return await service.get(sale_id)


@router.patch("/{sale_id}", response_model=SaleResponse)
async def update_sale(
    sale_id: uuid.UUID,
    payload: SaleUpdate,
    service: Annotated[SaleService, Depends(get_sale_service)],
):
    return await service.update(sale_id, payload)


@router.post("/{sale_id}/status", response_model=SaleResponse)
async def change_sale_status(
    sale_id: uuid.UUID,
    payload: SaleStatusChange,
    service: Annotated[SaleService, Depends(get_sale_service)],
):
    return await service.change_status(sale_id, payload)

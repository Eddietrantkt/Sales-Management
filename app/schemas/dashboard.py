from decimal import Decimal

from app.schemas.common import APIModel


class DashboardResponse(APIModel):
    open_opportunities: int
    open_pipeline_value: Decimal
    actual_won_value: Decimal
    opportunities_by_status: dict[str, int]

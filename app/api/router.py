from fastapi import APIRouter

from app.api.routes.dashboard import router as dashboard_router
from app.api.routes.dealers import router as dealers_router
from app.api.routes.health import router as health_router
from app.api.routes.opportunities import router as opportunities_router
from app.api.routes.sales import router as sales_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(sales_router, prefix="/api/v1")
api_router.include_router(dealers_router, prefix="/api/v1")
api_router.include_router(opportunities_router, prefix="/api/v1")
api_router.include_router(dashboard_router, prefix="/api/v1")

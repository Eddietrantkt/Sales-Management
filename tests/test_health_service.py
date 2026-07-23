import pytest

from app.services.health_service import DatabaseUnavailableError, HealthService


class FailingHealthRepository:
    async def ping_database(self) -> None:
        raise ConnectionRefusedError("PostgreSQL is offline")


@pytest.mark.asyncio
async def test_health_service_normalizes_driver_connection_errors() -> None:
    service = HealthService(FailingHealthRepository())  # type: ignore[arg-type]

    with pytest.raises(DatabaseUnavailableError, match="PostgreSQL ping failed"):
        await service.check_database()

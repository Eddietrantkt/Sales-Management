from app.repositories.health_repository import HealthRepository


class DatabaseUnavailableError(RuntimeError):
    """Raised when the health check cannot communicate with PostgreSQL."""


class HealthService:
    """Coordinates the operational database health check."""

    def __init__(self, repository: HealthRepository) -> None:
        self._repository = repository

    async def check_database(self) -> None:
        try:
            await self._repository.ping_database()
        except Exception as exc:
            # Async drivers may surface socket/DNS errors without wrapping them
            # in SQLAlchemyError. The health contract must still return 503.
            raise DatabaseUnavailableError("PostgreSQL ping failed") from exc

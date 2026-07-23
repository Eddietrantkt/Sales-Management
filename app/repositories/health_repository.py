from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


class HealthRepository:
    """Repository with the single non-business database operation."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def ping_database(self) -> None:
        await self._session.execute(text("SELECT 1"))

from collections.abc import AsyncIterator

import pytest

from app.core import database


class FakeSession:
    def __init__(self) -> None:
        self.rollback_called = False

    async def __aenter__(self) -> "FakeSession":
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def rollback(self) -> None:
        self.rollback_called = True


@pytest.mark.asyncio
async def test_db_dependency_creates_session_from_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    session = FakeSession()
    monkeypatch.setattr(database, "get_session_factory", lambda: lambda: session)

    dependency: AsyncIterator[object] = database.get_db_session()
    yielded_session = await anext(dependency)
    await dependency.aclose()

    assert yielded_session is session


@pytest.mark.asyncio
async def test_db_dependency_rolls_back_unhandled_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    session = FakeSession()
    monkeypatch.setattr(database, "get_session_factory", lambda: lambda: session)

    dependency: AsyncIterator[object] = database.get_db_session()
    await anext(dependency)
    with pytest.raises(RuntimeError, match="write failed"):
        await dependency.athrow(RuntimeError("write failed"))

    assert session.rollback_called is True

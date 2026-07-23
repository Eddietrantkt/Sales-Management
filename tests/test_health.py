from fastapi.testclient import TestClient

from app.api.deps import get_health_service
from app.main import app
from app.services.health_service import DatabaseUnavailableError


class AvailableHealthService:
    async def check_database(self) -> None:
        return None


class UnavailableHealthService:
    async def check_database(self) -> None:
        raise DatabaseUnavailableError("database offline")


def test_health_returns_ok_when_database_is_reachable() -> None:
    app.dependency_overrides[get_health_service] = lambda: AvailableHealthService()
    try:
        with TestClient(app) as client:
            response = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "reachable"}


def test_health_returns_503_when_database_is_unavailable() -> None:
    app.dependency_overrides[get_health_service] = lambda: UnavailableHealthService()
    try:
        with TestClient(app) as client:
            response = client.get("/health")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_application_exposes_required_business_routes_without_delete() -> None:
    exposed_routes = {
        (method, route.path)
        for route in app.routes
        for method in (route.methods or set())
        if route.path.startswith("/api/v1")
    }

    assert not {route for route in exposed_routes if route[0] == "DELETE"}
    assert {
        ("POST", "/api/v1/sales"),
        ("POST", "/api/v1/dealers"),
        ("POST", "/api/v1/dealers/{dealer_id}/reassign"),
        ("POST", "/api/v1/dealers/{dealer_id}/contacts/{contact_id}/primary"),
        ("POST", "/api/v1/opportunities/{opportunity_id}/transition"),
        ("POST", "/api/v1/opportunities/{opportunity_id}/close-won"),
        ("POST", "/api/v1/opportunities/{opportunity_id}/close-lost"),
        ("GET", "/api/v1/dashboard"),
    } <= exposed_routes

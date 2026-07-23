import uuid
from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.api.deps import get_sale_service
from app.core.errors import NotFoundError
from app.main import app
from app.models.sale import Sale


class MissingSaleService:
    async def get(self, sale_id: uuid.UUID):
        raise NotFoundError("Sale", sale_id)


class CreatingSaleService:
    def __init__(self) -> None:
        self.payload = None

    async def create(self, payload):
        self.payload = payload
        now = datetime.now(UTC)
        return Sale(
            id=uuid.uuid4(),
            name=payload.name,
            email=payload.email,
            phone=payload.phone,
            area=payload.area,
            experience_years=payload.experience_years,
            role=payload.role,
            gender=payload.gender,
            status=payload.status,
            created_at=now,
            updated_at=now,
        )


def test_request_validation_uses_consistent_error_envelope() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/sales",
            json={"name": "", "email": "not-an-email", "experience_years": 100},
        )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
    assert response.json()["error"]["message"] == "Request validation failed"
    assert isinstance(response.json()["error"]["details"], list)


def test_create_sale_normalizes_request_and_serializes_response() -> None:
    service = CreatingSaleService()
    app.dependency_overrides[get_sale_service] = lambda: service
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/sales",
                json={"name": "  Demo Sale  ", "email": "DEMO@EXAMPLE.COM"},
            )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 201
    assert response.json()["name"] == "Demo Sale"
    assert response.json()["email"] == "demo@example.com"


def test_business_errors_use_consistent_error_envelope() -> None:
    sale_id = uuid.uuid4()
    app.dependency_overrides[get_sale_service] = lambda: MissingSaleService()
    try:
        with TestClient(app) as client:
            response = client.get(f"/api/v1/sales/{sale_id}")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "not_found",
            "message": "Sale was not found",
            "details": {"resource": "Sale", "id": str(sale_id)},
        }
    }


def test_active_dealer_requires_nested_primary_contact() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/dealers",
            json={
                "sale_id": str(uuid.uuid4()),
                "code": "D001",
                "name": "Dealer without contact",
                "status": "active",
            },
        )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_close_lost_rejects_blank_reason_before_service_call() -> None:
    with TestClient(app) as client:
        response = client.post(
            f"/api/v1/opportunities/{uuid.uuid4()}/close-lost",
            json={"lost_reason": "   ", "closed_at": datetime.now(UTC).isoformat()},
        )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_openapi_has_no_authentication_security_scheme() -> None:
    schema = app.openapi()
    assert "securitySchemes" not in schema.get("components", {})

from typing import Literal

from app.schemas.common import APIModel


class HealthResponse(APIModel):
    status: Literal["ok"] = "ok"
    database: Literal["reachable"] = "reachable"

"""Optional local REST adapter; no production deployment is configured."""

from typing import Any, Optional

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from . import DeadlineRequest, get_capabilities, calculate_deadline


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    deadline_type: str
    anchor_date: str
    court: str
    service_method: str = "unknown"
    facts: dict[str, Any] = Field(default_factory=dict)
    order: Optional[dict[str, str]] = None
    days: Optional[int] = None
    direction: Optional[str] = None


app = FastAPI(title="NJ Court Deadlines", version="0.1.0")


@app.get("/healthz")
def health() -> dict[str, Any]:
    """Liveness only; this does not assert that legal coverage is available."""
    return {"status": "ok", "calculation_status": get_capabilities()["calculation_status"]}


@app.get("/v1/capabilities")
def capabilities() -> dict[str, Any]:
    return get_capabilities()


@app.post("/v1/deadlines")
def deadline(request: RequestModel) -> dict[str, Any]:
    return calculate_deadline(DeadlineRequest(**request.model_dump()))

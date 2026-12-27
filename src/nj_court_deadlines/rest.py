"""Optional local REST adapter; no production deployment is configured."""

from typing import Any, Optional

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

from . import DeadlineRequest, calculate_deadline, get_deadline_evidence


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


@app.post("/v1/deadlines")
def deadline(request: RequestModel) -> dict[str, Any]:
    return calculate_deadline(DeadlineRequest(**request.model_dump()))


@app.get("/v1/evidence")
def evidence(topic: str = "") -> dict[str, Any]:
    return get_deadline_evidence(topic)

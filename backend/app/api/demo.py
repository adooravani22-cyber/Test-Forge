"""Local demonstration endpoints for safe API and load testing."""

import asyncio
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

router = APIRouter(prefix="/demo", tags=["Demo Target (Local)"])

MAX_DEMO_DELAY_SECONDS = 3.0


class DemoPayload(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    value: int = Field(..., ge=0)
    tags: list[str] = Field(default_factory=list)


@router.get("/health")
async def demo_health() -> dict[str, Any]:
    """Local demonstration health-check endpoint."""
    return {
        "status": "ok",
        "service": "testforge-local-demo",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/items")
async def demo_items() -> dict[str, Any]:
    """Local demonstration GET endpoint returning sample JSON data."""
    return {
        "items": [
            {"id": 1, "name": "auth-service", "status": "healthy", "latency_ms": 14},
            {"id": 2, "name": "billing-api", "status": "healthy", "latency_ms": 28},
            {"id": 3, "name": "search-worker", "status": "degraded", "latency_ms": 142},
        ],
        "count": 3,
        "source": "local-demo",
    }


@router.post("/validate", status_code=201)
async def demo_validate(payload: DemoPayload) -> dict[str, Any]:
    """Local demonstration POST endpoint returning a validated JSON response."""
    return {
        "accepted": True,
        "received": payload.model_dump(),
        "source": "local-demo",
    }


@router.get("/delay")
async def demo_delay(
    seconds: float = Query(
        default=0.2,
        ge=0.0,
        le=MAX_DEMO_DELAY_SECONDS,
        description="Artificial delay in seconds (capped at 3.0s).",
    )
) -> dict[str, Any]:
    """Local demonstration GET endpoint with configurable artificial delay."""
    await asyncio.sleep(seconds)
    return {
        "delayed_seconds": seconds,
        "status": "completed",
        "source": "local-demo",
    }


@router.get("/error")
async def demo_error() -> None:
    """Local demonstration GET endpoint returning an intentional test error."""
    raise HTTPException(
        status_code=503,
        detail="Intentional local demonstration error for testing failure handling.",
    )

"""FastAPI application entry point for TestForge."""

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.demo import router as demo_router
from app.api.routes import router as api_router
from app.core.config import settings
from app.database.session import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize database tables on startup."""
    init_db()
    yield


app = FastAPI(
    title="TestForge API",
    description="Automated Software Testing & Performance Benchmarking Platform",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(demo_router)


@app.get("/health", tags=["System"])
async def health_check() -> dict[str, str]:
    """Verify that the TestForge backend is running."""
    return {"status": "healthy", "service": settings.app_name}

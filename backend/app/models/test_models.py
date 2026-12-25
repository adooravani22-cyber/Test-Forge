"""SQLAlchemy ORM models for TestForge."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class TestRun(Base):
    """Represents a single API test execution or load test run."""

    __tablename__ = "test_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    test_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    target_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    http_method: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    total_requests: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    success_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    avg_response_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    min_response_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    max_response_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    median_response_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    p95_response_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    requests_per_second: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    error_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    request_headers_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    assertions_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    results: Mapped[list["RequestResult"]] = relationship(
        "RequestResult",
        back_populates="test_run",
        cascade="all, delete-orphan",
    )


class RequestResult(Base):
    """Represents an individual HTTP request outcome within a TestRun."""

    __tablename__ = "request_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    test_run_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("test_runs.id", ondelete="CASCADE"), index=True
    )
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_time_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_headers_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_body_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )

    test_run: Mapped["TestRun"] = relationship("TestRun", back_populates="results")


class SavedTestCase(Base):
    """Reusable API test case configuration saved by the user."""

    __tablename__ = "saved_test_cases"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    http_method: Mapped[str] = mapped_column(String(10), nullable=False)
    target_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    headers_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    query_params_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_status: Mapped[int] = mapped_column(Integer, nullable=False, default=200)
    expected_content_type: Mapped[str | None] = mapped_column(String(120), nullable=True)
    json_assertions_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    timeout_seconds: Mapped[float] = mapped_column(Float, nullable=False, default=5.0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, onupdate=_utc_now
    )

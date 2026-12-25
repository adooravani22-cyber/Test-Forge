"""Pydantic schemas for API testing, load testing, history, and saved test cases."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]


class JsonAssertion(BaseModel):
    """Assertion checking a JSON field path against an expected value."""

    field: str = Field(..., min_length=1, description="Dot-separated JSON path, e.g. 'status' or 'data.count'")
    expected: Any = Field(..., description="Expected value at the given JSON path")


class ApiTestRequest(BaseModel):
    """Request payload for executing a single API test."""

    url: str = Field(..., min_length=1)
    method: HttpMethod = "GET"
    headers: dict[str, str] = Field(default_factory=dict)
    query_params: dict[str, str] = Field(default_factory=dict)
    body: Any | None = None
    timeout_seconds: float = Field(default=5.0, gt=0.0, le=30.0)
    expected_status: int = Field(default=200, ge=100, le=599)
    expected_content_type: str | None = None
    json_assertions: list[JsonAssertion] = Field(default_factory=list)


class AssertionResult(BaseModel):
    """Structured outcome of a single response assertion."""

    name: str
    passed: bool
    expected: Any
    actual: Any
    message: str


class ApiTestResponse(BaseModel):
    """Structured result of a single API test execution."""

    run_id: str
    status: Literal["passed", "failed", "error"]
    target_url: str
    http_method: str
    status_code: int | None = None
    response_time_ms: float
    response_headers: dict[str, str] = Field(default_factory=dict)
    response_body: Any | None = None
    assertions: list[AssertionResult] = Field(default_factory=list)
    error_message: str | None = None
    started_at: datetime
    completed_at: datetime


class LoadTestRequest(BaseModel):
    """Request payload for executing a controlled GET load test."""

    url: str = Field(..., min_length=1)
    total_requests: int = Field(..., ge=1, le=500)
    concurrency: int = Field(..., ge=1, le=20)
    timeout_seconds: float = Field(default=5.0, gt=0.0, le=10.0)
    headers: dict[str, str] = Field(default_factory=dict)


class LatencyMetrics(BaseModel):
    """Aggregated latency and throughput metrics for a load test."""

    total_requests: int
    successful_requests: int
    failed_requests: int
    avg_response_ms: float
    min_response_ms: float
    max_response_ms: float
    median_response_ms: float
    p95_response_ms: float
    requests_per_second: float
    error_percentage: float


class LoadTestResponse(BaseModel):
    """Structured result of a load test execution."""

    run_id: str
    status: Literal["passed", "failed", "error"]
    target_url: str
    http_method: str = "GET"
    metrics: LatencyMetrics
    latencies_ms: list[float] = Field(default_factory=list)
    status_code_distribution: dict[str, int] = Field(default_factory=dict)
    error_samples: list[str] = Field(default_factory=list)
    started_at: datetime
    completed_at: datetime


class TestRunSummary(BaseModel):
    """Summary representation of a TestRun for history lists."""

    id: str
    test_type: str
    target_url: str
    http_method: str
    status: str
    started_at: datetime
    completed_at: datetime
    total_requests: int
    success_count: int
    failure_count: int
    avg_response_ms: float
    p95_response_ms: float
    requests_per_second: float
    error_percentage: float
    error_message: str | None = None


class RequestResultOut(BaseModel):
    """Individual request result record."""

    id: int
    sequence_number: int
    status_code: int | None
    response_time_ms: float
    success: bool
    error_message: str | None
    response_body_preview: str | None


class TestRunDetail(TestRunSummary):
    """Full report for a single TestRun."""

    min_response_ms: float
    max_response_ms: float
    median_response_ms: float
    request_headers: dict[str, str] = Field(default_factory=dict)
    assertions: list[AssertionResult] = Field(default_factory=list)
    results: list[RequestResultOut] = Field(default_factory=list)


class DashboardStats(BaseModel):
    """Aggregated statistics for the Overview dashboard."""

    total_runs: int
    passed_runs: int
    failed_runs: int
    avg_response_ms: float
    recent_runs: list[TestRunSummary]
    performance_trend: list[dict[str, Any]]


class SavedTestCaseCreate(BaseModel):
    """Payload to save a reusable API test case."""

    name: str = Field(..., min_length=1, max_length=120)
    description: str | None = None
    http_method: HttpMethod = "GET"
    target_url: str = Field(..., min_length=1)
    headers: dict[str, str] = Field(default_factory=dict)
    query_params: dict[str, str] = Field(default_factory=dict)
    body: Any | None = None
    expected_status: int = Field(default=200, ge=100, le=599)
    expected_content_type: str | None = None
    json_assertions: list[JsonAssertion] = Field(default_factory=list)
    timeout_seconds: float = Field(default=5.0, gt=0.0, le=30.0)


class SavedTestCaseOut(SavedTestCaseCreate):
    """Saved test case returned by the API."""

    id: str
    created_at: datetime
    updated_at: datetime

"""REST API routes for TestForge."""

import csv
import io
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.test_models import SavedTestCase, TestRun
from app.schemas.testing import (
    ApiTestRequest,
    ApiTestResponse,
    AssertionResult,
    DashboardStats,
    LoadTestRequest,
    LoadTestResponse,
    RequestResultOut,
    SavedTestCaseCreate,
    SavedTestCaseOut,
    TestRunDetail,
    TestRunSummary,
)
from app.services.api_tester import execute_api_test
from app.services.load_tester import execute_load_test
from app.utils.security import URLValidationError, redact_headers

router = APIRouter(prefix="/api", tags=["TestForge API"])


def _to_run_summary(run: TestRun) -> TestRunSummary:
    return TestRunSummary(
        id=run.id,
        test_type=run.test_type,
        target_url=run.target_url,
        http_method=run.http_method,
        status=run.status,
        started_at=run.started_at,
        completed_at=run.completed_at,
        total_requests=run.total_requests,
        success_count=run.success_count,
        failure_count=run.failure_count,
        avg_response_ms=run.avg_response_ms,
        p95_response_ms=run.p95_response_ms,
        requests_per_second=run.requests_per_second,
        error_percentage=run.error_percentage,
        error_message=run.error_message,
    )


@router.post("/tests/execute", response_model=ApiTestResponse)
async def run_api_test(
    payload: ApiTestRequest,
    db: Session = Depends(get_db),
) -> ApiTestResponse:
    """Execute a single API test and store the result."""
    try:
        return await execute_api_test(payload, db)
    except URLValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/load-tests/execute", response_model=LoadTestResponse)
async def run_load_test(
    payload: LoadTestRequest,
    db: Session = Depends(get_db),
) -> LoadTestResponse:
    """Execute a controlled GET load test against an allow-listed host."""
    try:
        return await execute_load_test(payload, db)
    except URLValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/dashboard/stats", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)) -> DashboardStats:
    """Return aggregated metrics and recent activity for the Overview page."""
    total_runs = db.query(func.count(TestRun.id)).scalar() or 0
    passed_runs = (
        db.query(func.count(TestRun.id))
        .filter(TestRun.status == "passed")
        .scalar()
        or 0
    )
    failed_runs = total_runs - passed_runs
    avg_ms = db.query(func.avg(TestRun.avg_response_ms)).scalar() or 0.0

    recent = (
        db.query(TestRun)
        .order_by(desc(TestRun.started_at))
        .limit(10)
        .all()
    )
    trend_runs = list(reversed(recent))
    performance_trend = [
        {
            "id": r.id[:8],
            "label": r.started_at.strftime("%H:%M:%S"),
            "avg_ms": r.avg_response_ms,
            "p95_ms": r.p95_response_ms,
            "type": r.test_type,
        }
        for r in trend_runs
    ]

    return DashboardStats(
        total_runs=total_runs,
        passed_runs=passed_runs,
        failed_runs=failed_runs,
        avg_response_ms=round(float(avg_ms), 2),
        recent_runs=[_to_run_summary(r) for r in recent],
        performance_trend=performance_trend,
    )


@router.get("/runs", response_model=list[TestRunSummary])
def list_test_runs(
    test_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> list[TestRunSummary]:
    """List historical test runs with optional filtering."""
    query = db.query(TestRun)
    if test_type:
        query = query.filter(TestRun.test_type == test_type)
    if status:
        query = query.filter(TestRun.status == status)
    if search:
        query = query.filter(TestRun.target_url.ilike(f"%{search}%"))

    runs = query.order_by(desc(TestRun.started_at)).limit(limit).all()
    return [_to_run_summary(r) for r in runs]


def _sanitize_csv_cell(value: Any) -> str:
    """Escape leading formula characters to prevent CSV formula injection."""
    text = str(value) if value is not None else ""
    if text.lstrip().startswith(("=", "+", "-", "@")):
        return f"'{text}"
    return text


@router.get("/runs/export/csv")
def export_runs_csv(db: Session = Depends(get_db)) -> StreamingResponse:
    """Export all test runs as a CSV file."""
    runs = db.query(TestRun).order_by(desc(TestRun.started_at)).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "id",
            "test_type",
            "http_method",
            "target_url",
            "status",
            "total_requests",
            "success_count",
            "failure_count",
            "avg_response_ms",
            "p95_response_ms",
            "requests_per_second",
            "error_percentage",
            "started_at",
        ]
    )
    for r in runs:
        writer.writerow(
            [
                _sanitize_csv_cell(r.id),
                _sanitize_csv_cell(r.test_type),
                _sanitize_csv_cell(r.http_method),
                _sanitize_csv_cell(r.target_url),
                _sanitize_csv_cell(r.status),
                r.total_requests,
                r.success_count,
                r.failure_count,
                r.avg_response_ms,
                r.p95_response_ms,
                r.requests_per_second,
                r.error_percentage,
                r.started_at.isoformat(),
            ]
        )

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=testforge_runs.csv"},
    )


@router.get("/runs/{run_id}", response_model=TestRunDetail)
def get_test_run_detail(run_id: str, db: Session = Depends(get_db)) -> TestRunDetail:
    """Return full details for a single test run."""
    run = db.query(TestRun).filter(TestRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Test run not found.")

    headers = json.loads(run.request_headers_json) if run.request_headers_json else {}
    raw_assertions = json.loads(run.assertions_json) if run.assertions_json else []
    assertions = [AssertionResult(**a) for a in raw_assertions]

    return TestRunDetail(
        **_to_run_summary(run).model_dump(),
        min_response_ms=run.min_response_ms,
        max_response_ms=run.max_response_ms,
        median_response_ms=run.median_response_ms,
        request_headers=headers,
        assertions=assertions,
        results=[
            RequestResultOut(
                id=res.id,
                sequence_number=res.sequence_number,
                status_code=res.status_code,
                response_time_ms=res.response_time_ms,
                success=res.success,
                error_message=res.error_message,
                response_body_preview=res.response_body_preview,
            )
            for res in run.results
        ],
    )


@router.get("/runs/{run_id}/export/json")
def export_run_json(run_id: str, db: Session = Depends(get_db)) -> Response:
    """Export an individual test run report as a JSON file."""
    detail = get_test_run_detail(run_id, db)
    return Response(
        content=detail.model_dump_json(indent=2),
        media_type="application/json",
        headers={
            "Content-Disposition": f"attachment; filename=testforge_run_{run_id[:8]}.json"
        },
    )


def _to_saved_case_out(case: SavedTestCase) -> SavedTestCaseOut:
    """Convert a SavedTestCase ORM model into its Pydantic response schema."""
    return SavedTestCaseOut(
        id=case.id,
        name=case.name,
        description=case.description,
        http_method=case.http_method,
        target_url=case.target_url,
        headers=json.loads(case.headers_json) if case.headers_json else {},
        query_params=json.loads(case.query_params_json) if case.query_params_json else {},
        body=json.loads(case.body_json) if case.body_json else None,
        expected_status=case.expected_status,
        expected_content_type=case.expected_content_type,
        json_assertions=json.loads(case.json_assertions_json)
        if case.json_assertions_json
        else [],
        timeout_seconds=case.timeout_seconds,
        created_at=case.created_at,
        updated_at=case.updated_at,
    )


@router.get("/test-cases", response_model=list[SavedTestCaseOut])
def list_saved_test_cases(db: Session = Depends(get_db)) -> list[SavedTestCaseOut]:
    """List all saved reusable API test cases."""
    cases = db.query(SavedTestCase).order_by(desc(SavedTestCase.updated_at)).all()
    return [_to_saved_case_out(c) for c in cases]


@router.post("/test-cases", response_model=SavedTestCaseOut, status_code=201)
def create_saved_test_case(
    payload: SavedTestCaseCreate, db: Session = Depends(get_db)
) -> SavedTestCaseOut:
    """Save a reusable API test case (with sensitive headers redacted)."""
    case = SavedTestCase(
        name=payload.name,
        description=payload.description,
        http_method=payload.http_method,
        target_url=payload.target_url,
        headers_json=json.dumps(redact_headers(payload.headers)),
        query_params_json=json.dumps(payload.query_params),
        body_json=json.dumps(payload.body) if payload.body is not None else None,
        expected_status=payload.expected_status,
        expected_content_type=payload.expected_content_type,
        json_assertions_json=json.dumps(
            [a.model_dump() for a in payload.json_assertions]
        ),
        timeout_seconds=payload.timeout_seconds,
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    return _to_saved_case_out(case)


@router.delete("/test-cases/{case_id}", status_code=204)
def delete_saved_test_case(case_id: str, db: Session = Depends(get_db)) -> None:
    """Delete a saved test case."""
    case = db.query(SavedTestCase).filter(SavedTestCase.id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="Saved test case not found.")
    db.delete(case)
    db.commit()

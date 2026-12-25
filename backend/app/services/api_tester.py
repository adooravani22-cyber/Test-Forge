"""Service for executing single API tests and persisting results."""

import json
import time
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.models.test_models import RequestResult, TestRun
from app.schemas.testing import ApiTestRequest, ApiTestResponse, AssertionResult
from app.services.validator import validate_response
from app.utils.security import redact_headers, validate_api_test_url


async def execute_api_test(
    payload: ApiTestRequest,
    db: Session,
    transport: httpx.AsyncBaseTransport | None = None,
) -> ApiTestResponse:
    """Execute an HTTP request, validate the response, and store the run."""
    target_url = validate_api_test_url(payload.url)
    started_at = datetime.now(timezone.utc)
    start_perf = time.perf_counter()

    status_code: int | None = None
    response_headers: dict[str, str] = {}
    parsed_body: Any = None
    is_json_body = False
    assertions: list[AssertionResult] = []
    error_message: str | None = None
    run_status = "error"

    client_kwargs: dict[str, Any] = {
        "timeout": httpx.Timeout(payload.timeout_seconds),
        "follow_redirects": False,
    }
    if transport is not None:
        client_kwargs["transport"] = transport

    try:
        async with httpx.AsyncClient(**client_kwargs) as client:
            request_kwargs: dict[str, Any] = {
                "method": payload.method,
                "url": target_url,
                "headers": payload.headers,
                "params": payload.query_params,
            }
            if payload.body is not None and payload.method in {"POST", "PUT", "PATCH"}:
                request_kwargs["json"] = payload.body

            response = await client.request(**request_kwargs)
            elapsed_ms = round((time.perf_counter() - start_perf) * 1000.0, 2)
            status_code = response.status_code
            response_headers = dict(response.headers)

            try:
                parsed_body = response.json()
                is_json_body = True
            except ValueError:
                parsed_body = response.text

            assertions = validate_response(
                status_code=status_code,
                headers=response_headers,
                parsed_body=parsed_body,
                is_json_body=is_json_body,
                expected_status=payload.expected_status,
                expected_content_type=payload.expected_content_type,
                json_assertions=payload.json_assertions,
            )
            all_passed = all(a.passed for a in assertions)
            run_status = "passed" if all_passed else "failed"

    except httpx.TimeoutException:
        elapsed_ms = round((time.perf_counter() - start_perf) * 1000.0, 2)
        error_message = f"Request timed out after {payload.timeout_seconds}s."
        run_status = "error"
    except httpx.ConnectError as exc:
        elapsed_ms = round((time.perf_counter() - start_perf) * 1000.0, 2)
        error_message = f"Connection error: {exc}"
        run_status = "error"
    except httpx.HTTPError as exc:
        elapsed_ms = round((time.perf_counter() - start_perf) * 1000.0, 2)
        error_message = f"HTTP error: {exc}"
        run_status = "error"

    completed_at = datetime.now(timezone.utc)
    redacted_req_headers = redact_headers(payload.headers)
    is_success = run_status == "passed"

    body_preview = (
        json.dumps(parsed_body)[:2000]
        if is_json_body
        else (str(parsed_body)[:2000] if parsed_body is not None else None)
    )

    test_run = TestRun(
        test_type="api",
        target_url=target_url,
        http_method=payload.method,
        status=run_status,
        started_at=started_at,
        completed_at=completed_at,
        total_requests=1,
        success_count=1 if is_success else 0,
        failure_count=0 if is_success else 1,
        avg_response_ms=elapsed_ms,
        min_response_ms=elapsed_ms,
        max_response_ms=elapsed_ms,
        median_response_ms=elapsed_ms,
        p95_response_ms=elapsed_ms,
        requests_per_second=round(1000.0 / elapsed_ms, 2) if elapsed_ms > 0 else 0.0,
        error_percentage=0.0 if is_success else 100.0,
        request_headers_json=json.dumps(redacted_req_headers),
        assertions_json=json.dumps([a.model_dump() for a in assertions]),
        error_message=error_message,
    )
    db.add(test_run)
    db.flush()

    req_result = RequestResult(
        test_run_id=test_run.id,
        sequence_number=1,
        status_code=status_code,
        response_time_ms=elapsed_ms,
        success=is_success,
        error_message=error_message,
        response_headers_json=json.dumps(redact_headers(response_headers)),
        response_body_preview=body_preview,
    )
    db.add(req_result)
    db.commit()
    db.refresh(test_run)

    return ApiTestResponse(
        run_id=test_run.id,
        status=run_status,
        target_url=target_url,
        http_method=payload.method,
        status_code=status_code,
        response_time_ms=elapsed_ms,
        response_headers=response_headers,
        response_body=parsed_body,
        assertions=assertions,
        error_message=error_message,
        started_at=started_at,
        completed_at=completed_at,
    )

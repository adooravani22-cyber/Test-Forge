"""Service for executing controlled asynchronous GET load tests."""

import asyncio
import json
import time
from collections import Counter
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.test_models import RequestResult, TestRun
from app.schemas.testing import LoadTestRequest, LoadTestResponse
from app.services.metrics import compute_latency_metrics
from app.utils.security import redact_headers, validate_load_test_url


async def execute_load_test(
    payload: LoadTestRequest,
    db: Session,
    transport: httpx.AsyncBaseTransport | None = None,
) -> LoadTestResponse:
    """Execute a bounded concurrent GET load test against an allow-listed host."""
    target_url = validate_load_test_url(payload.url)

    # Enforce server-side safety caps regardless of client input
    total_requests = min(payload.total_requests, settings.max_total_requests)
    concurrency = min(payload.concurrency, settings.max_concurrent_requests)
    timeout_seconds = min(
        payload.timeout_seconds, settings.max_request_timeout_seconds
    )

    started_at = datetime.now(timezone.utc)
    overall_start = time.perf_counter()
    semaphore = asyncio.Semaphore(concurrency)

    client_kwargs: dict[str, Any] = {
        "timeout": httpx.Timeout(timeout_seconds),
        "follow_redirects": False,  # Never follow redirects to unapproved hosts
    }
    if transport is not None:
        client_kwargs["transport"] = transport

    async def _run_one(
        client: httpx.AsyncClient, seq: int
    ) -> tuple[int, int | None, float, bool, str | None]:
        async with semaphore:
            req_start = time.perf_counter()
            try:
                resp = await client.get(target_url, headers=payload.headers)
                elapsed_ms = round((time.perf_counter() - req_start) * 1000.0, 2)
                ok = 200 <= resp.status_code < 400
                err = None if ok else f"HTTP {resp.status_code}"
                return seq, resp.status_code, elapsed_ms, ok, err
            except httpx.TimeoutException:
                elapsed_ms = round((time.perf_counter() - req_start) * 1000.0, 2)
                return seq, None, elapsed_ms, False, f"Timeout after {timeout_seconds}s"
            except httpx.HTTPError as exc:
                elapsed_ms = round((time.perf_counter() - req_start) * 1000.0, 2)
                return seq, None, elapsed_ms, False, str(exc)

    async with httpx.AsyncClient(**client_kwargs) as client:
        tasks = [_run_one(client, i + 1) for i in range(total_requests)]
        outcomes = await asyncio.gather(*tasks)

    total_duration_s = max(time.perf_counter() - overall_start, 0.001)
    completed_at = datetime.now(timezone.utc)

    latencies_ms = [item[2] for item in outcomes]
    successful_requests = sum(1 for item in outcomes if item[3])
    failed_requests = total_requests - successful_requests

    status_counts = Counter(
        str(item[1]) if item[1] is not None else "ERR" for item in outcomes
    )
    error_samples = list(
        dict.fromkeys(item[4] for item in outcomes if item[4] is not None)
    )[:5]

    metrics = compute_latency_metrics(
        latencies_ms=latencies_ms,
        successful_requests=successful_requests,
        failed_requests=failed_requests,
        total_duration_seconds=total_duration_s,
    )

    run_status = "passed" if failed_requests == 0 else "failed"
    redacted_headers = redact_headers(payload.headers)

    test_run = TestRun(
        test_type="load",
        target_url=target_url,
        http_method="GET",
        status=run_status,
        started_at=started_at,
        completed_at=completed_at,
        total_requests=metrics.total_requests,
        success_count=metrics.successful_requests,
        failure_count=metrics.failed_requests,
        avg_response_ms=metrics.avg_response_ms,
        min_response_ms=metrics.min_response_ms,
        max_response_ms=metrics.max_response_ms,
        median_response_ms=metrics.median_response_ms,
        p95_response_ms=metrics.p95_response_ms,
        requests_per_second=metrics.requests_per_second,
        error_percentage=metrics.error_percentage,
        request_headers_json=json.dumps(redacted_headers),
        error_message="; ".join(error_samples) if error_samples else None,
    )
    db.add(test_run)
    db.flush()

    db.add_all(
        [
            RequestResult(
                test_run_id=test_run.id,
                sequence_number=seq,
                status_code=code,
                response_time_ms=lat,
                success=ok,
                error_message=err,
            )
            for seq, code, lat, ok, err in outcomes
        ]
    )
    db.commit()
    db.refresh(test_run)

    return LoadTestResponse(
        run_id=test_run.id,
        status=run_status,
        target_url=target_url,
        http_method="GET",
        metrics=metrics,
        latencies_ms=latencies_ms,
        status_code_distribution=dict(status_counts),
        error_samples=error_samples,
        started_at=started_at,
        completed_at=completed_at,
    )

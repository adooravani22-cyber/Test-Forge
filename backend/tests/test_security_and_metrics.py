"""Unit tests for security controls, latency metrics, and response validation."""

import pytest

from app.schemas.testing import JsonAssertion
from app.services.metrics import calculate_percentile, compute_latency_metrics
from app.services.validator import validate_response
from app.utils.security import (
    URLValidationError,
    redact_headers,
    validate_api_test_url,
    validate_load_test_url,
    validate_url,
)


def test_validate_url_accepts_http_and_https() -> None:
    assert validate_url("http://localhost:8000/demo/health") == "http://localhost:8000/demo/health"
    assert validate_url("https://example.com/api") == "https://example.com/api"


@pytest.mark.parametrize(
    "bad_url",
    [
        "ftp://example.com/file",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "not-a-url",
        "http://",
    ],
)
def test_validate_url_rejects_invalid_or_unsupported_schemes(bad_url: str) -> None:
    with pytest.raises(URLValidationError):
        validate_url(bad_url)


def test_validate_load_test_url_allows_localhost_only_by_default() -> None:
    assert validate_load_test_url("http://localhost:8000/demo/items")
    assert validate_load_test_url("http://127.0.0.1:8000/demo/items")
    assert validate_load_test_url("http://[::1]:8000/demo/items")

    with pytest.raises(URLValidationError, match="not permitted"):
        validate_load_test_url("https://example.com/api")


def test_redact_headers_masks_sensitive_keys() -> None:
    headers = {
        "Authorization": "Bearer secret-token",
        "X-API-Key": "12345",
        "Content-Type": "application/json",
    }
    redacted = redact_headers(headers)
    assert redacted["Authorization"] == "[REDACTED]"
    assert redacted["X-API-Key"] == "[REDACTED]"
    assert redacted["Content-Type"] == "application/json"


def test_percentile_and_latency_metrics() -> None:
    values = [10.0, 20.0, 30.0, 40.0, 50.0]
    assert calculate_percentile(values, 95.0) == 48.0
    assert calculate_percentile([], 95.0) == 0.0

    metrics = compute_latency_metrics(
        latencies_ms=values,
        successful_requests=4,
        failed_requests=1,
        total_duration_seconds=2.0,
    )
    assert metrics.total_requests == 5
    assert metrics.avg_response_ms == 30.0
    assert metrics.min_response_ms == 10.0
    assert metrics.max_response_ms == 50.0
    assert metrics.median_response_ms == 30.0
    assert metrics.p95_response_ms == 48.0
    assert metrics.requests_per_second == 2.5
    assert metrics.error_percentage == 20.0


def test_validate_response_checks_status_content_type_and_json() -> None:
    assertions = validate_response(
        status_code=200,
        headers={"content-type": "application/json; charset=utf-8"},
        parsed_body={"status": "ok", "meta": {"count": 3}},
        is_json_body=True,
        expected_status=200,
        expected_content_type="application/json",
        json_assertions=[
            JsonAssertion(field="status", expected="ok"),
            JsonAssertion(field="meta.count", expected=3),
        ],
    )
    assert len(assertions) == 4
    assert all(a.passed for a in assertions)


@pytest.mark.parametrize(
    "blocked_url",
    [
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/internal",
        "http://192.168.1.10/admin",
    ],
)
def test_validate_api_test_url_blocks_private_and_metadata_ips(
    blocked_url: str,
) -> None:
    with pytest.raises(URLValidationError, match="blocked"):
        validate_api_test_url(blocked_url)


def test_validate_api_test_url_allows_localhost_demo() -> None:
    assert (
        validate_api_test_url("http://127.0.0.1:8000/demo/health")
        == "http://127.0.0.1:8000/demo/health"
    )

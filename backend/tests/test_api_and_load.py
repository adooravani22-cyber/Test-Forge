"""Integration tests for API execution, load testing, DB storage, and reports."""

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.schemas.testing import ApiTestRequest, LoadTestRequest
from app.services.api_tester import execute_api_test
from app.services.load_tester import execute_load_test


@pytest.mark.asyncio
async def test_execute_api_test_get_and_post_with_mock_transport(
    db_session: Session,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(
                200,
                json={"status": "ok", "items": [1, 2]},
                headers={"content-type": "application/json"},
            )
        return httpx.Response(
            201,
            json={"accepted": True},
            headers={"content-type": "application/json"},
        )

    transport = httpx.MockTransport(handler)

    get_res = await execute_api_test(
        ApiTestRequest(
            url="http://localhost:8000/demo/items",
            method="GET",
            headers={"Authorization": "Bearer top-secret"},
            expected_status=200,
            expected_content_type="application/json",
        ),
        db_session,
        transport=transport,
    )
    assert get_res.status == "passed"
    assert get_res.status_code == 200

    post_res = await execute_api_test(
        ApiTestRequest(
            url="http://localhost:8000/demo/validate",
            method="POST",
            body={"name": "probe", "value": 42},
            expected_status=201,
        ),
        db_session,
        transport=transport,
    )
    assert post_res.status == "passed"
    assert post_res.status_code == 201


@pytest.mark.asyncio
async def test_execute_api_test_timeout_and_connection_error(
    db_session: Session,
) -> None:
    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out")

    res_timeout = await execute_api_test(
        ApiTestRequest(url="http://localhost:8000/demo/delay", timeout_seconds=1.0),
        db_session,
        transport=httpx.MockTransport(timeout_handler),
    )
    assert res_timeout.status == "error"
    assert "timed out" in (res_timeout.error_message or "").lower()

    def connect_err_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused", request=request)

    res_conn = await execute_api_test(
        ApiTestRequest(url="http://localhost:9999/unreachable"),
        db_session,
        transport=httpx.MockTransport(connect_err_handler),
    )
    assert res_conn.status == "error"
    assert "connection error" in (res_conn.error_message or "").lower()


def test_load_test_schema_enforces_limits() -> None:
    with pytest.raises(ValidationError):
        LoadTestRequest(
            url="http://localhost:8000/demo/health",
            total_requests=501,
            concurrency=5,
        )
    with pytest.raises(ValidationError):
        LoadTestRequest(
            url="http://localhost:8000/demo/health",
            total_requests=10,
            concurrency=21,
        )


@pytest.mark.asyncio
async def test_execute_load_test_and_history_endpoints(
    db_session: Session, client: TestClient
) -> None:
    transport = httpx.MockTransport(
        lambda _req: httpx.Response(200, json={"status": "ok"})
    )
    load_res = await execute_load_test(
        LoadTestRequest(
            url="http://localhost:8000/demo/health",
            total_requests=10,
            concurrency=3,
            timeout_seconds=2.0,
        ),
        db_session,
        transport=transport,
    )
    assert load_res.status == "passed"
    assert load_res.metrics.total_requests == 10
    assert load_res.metrics.successful_requests == 10

    runs_resp = client.get("/api/runs")
    assert runs_resp.status_code == 200
    assert len(runs_resp.json()) == 1

    detail_resp = client.get(f"/api/runs/{load_res.run_id}")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["total_requests"] == 10

    csv_resp = client.get("/api/runs/export/csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]

    json_resp = client.get(f"/api/runs/{load_res.run_id}/export/json")
    assert json_resp.status_code == 200
    assert json_resp.headers["content-type"] == "application/json"


def test_api_routes_reject_unapproved_load_test_host(client: TestClient) -> None:
    resp = client.post(
        "/api/load-tests/execute",
        json={
            "url": "https://example.com/api",
            "total_requests": 5,
            "concurrency": 2,
            "timeout_seconds": 2.0,
        },
    )
    assert resp.status_code == 400
    assert "not permitted" in resp.json()["detail"]


def test_demo_endpoints_and_dashboard_stats(client: TestClient) -> None:
    assert client.get("/demo/health").status_code == 200
    assert client.get("/demo/items").status_code == 200
    assert (
        client.post("/demo/validate", json={"name": "test", "value": 1}).status_code
        == 201
    )
    assert client.get("/demo/error").status_code == 503
    stats = client.get("/api/dashboard/stats")
    assert stats.status_code == 200
    assert "total_runs" in stats.json()


@pytest.mark.asyncio
@pytest.mark.parametrize("method", ["PUT", "PATCH", "DELETE"])
async def test_execute_api_test_put_patch_delete(
    db_session: Session, method: str
) -> None:
    transport = httpx.MockTransport(
        lambda req: httpx.Response(200, json={"method": req.method})
    )
    res = await execute_api_test(
        ApiTestRequest(
            url="http://localhost:8000/demo/items",
            method=method,
            body={"update": True} if method != "DELETE" else None,
            expected_status=200,
        ),
        db_session,
        transport=transport,
    )
    assert res.status == "passed"
    assert res.http_method == method


@pytest.mark.asyncio
async def test_execute_api_test_does_not_follow_redirects(
    db_session: Session,
) -> None:
    transport = httpx.MockTransport(
        lambda _req: httpx.Response(
            302, headers={"Location": "http://169.254.169.254/latest/meta-data/"}
        )
    )
    res = await execute_api_test(
        ApiTestRequest(
            url="http://localhost:8000/demo/items",
            expected_status=200,
        ),
        db_session,
        transport=transport,
    )
    assert res.status == "failed"
    assert res.status_code == 302


@pytest.mark.asyncio
async def test_response_headers_redacted_in_sqlite_and_csv_formula_escaped(
    db_session: Session, client: TestClient
) -> None:
    from app.models.test_models import RequestResult, TestRun

    transport = httpx.MockTransport(
        lambda _req: httpx.Response(
            200,
            json={"ok": True},
            headers={
                "Set-Cookie": "session=supersecret",
                "X-Auth-Token": "tok-123",
                "Content-Type": "application/json",
            },
        )
    )
    await execute_api_test(
        ApiTestRequest(url="http://localhost:8000/demo/items"),
        db_session,
        transport=transport,
    )
    stored_result = db_session.query(RequestResult).first()
    assert stored_result is not None
    assert "supersecret" not in (stored_result.response_headers_json or "")
    assert "tok-123" not in (stored_result.response_headers_json or "")
    assert "[REDACTED]" in (stored_result.response_headers_json or "")

    # Insert a TestRun with a formula-like URL to verify CSV escaping
    formula_run = TestRun(
        test_type="api",
        target_url="=cmd|' /C calc'!A0",
        http_method="GET",
        status="passed",
    )
    db_session.add(formula_run)
    db_session.commit()

    csv_resp = client.get("/api/runs/export/csv")
    assert csv_resp.status_code == 200
    assert "'=cmd|" in csv_resp.text


def test_saved_test_case_crud_and_header_redaction(client: TestClient) -> None:
    create_resp = client.post(
        "/api/test-cases",
        json={
            "name": "Demo Items Check",
            "http_method": "GET",
            "target_url": "http://127.0.0.1:8000/demo/items",
            "headers": {"Authorization": "Bearer secret-jwt", "Accept": "application/json"},
            "expected_status": 200,
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["headers"]["Authorization"] == "[REDACTED]"
    assert created["headers"]["Accept"] == "application/json"

    list_resp = client.get("/api/test-cases")
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    del_resp = client.delete(f"/api/test-cases/{created['id']}")
    assert del_resp.status_code == 204
    assert client.get("/api/test-cases").json() == []

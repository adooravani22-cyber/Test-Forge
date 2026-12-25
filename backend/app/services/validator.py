"""Reusable response validation logic for API tests."""

from typing import Any

from app.schemas.testing import AssertionResult, JsonAssertion


def _extract_json_path(data: Any, path: str) -> tuple[bool, Any]:
    """Traverse a dot-separated path in a parsed JSON object."""
    current = data
    for segment in path.split("."):
        if isinstance(current, dict) and segment in current:
            current = current[segment]
        elif isinstance(current, list) and segment.isdigit():
            idx = int(segment)
            if 0 <= idx < len(current):
                current = current[idx]
            else:
                return False, None
        else:
            return False, None
    return True, current


def validate_response(
    *,
    status_code: int,
    headers: dict[str, str],
    parsed_body: Any,
    is_json_body: bool,
    expected_status: int,
    expected_content_type: str | None = None,
    json_assertions: list[JsonAssertion] | None = None,
) -> list[AssertionResult]:
    """Run status, content-type, and JSON field assertions on an HTTP response."""
    results: list[AssertionResult] = []

    status_ok = status_code == expected_status
    results.append(
        AssertionResult(
            name="Status Code",
            passed=status_ok,
            expected=expected_status,
            actual=status_code,
            message=(
                f"Expected status {expected_status}, got {status_code}."
                if not status_ok
                else f"Status code matched {expected_status}."
            ),
        )
    )

    if expected_content_type:
        actual_ct = next(
            (v for k, v in headers.items() if k.lower() == "content-type"),
            "",
        )
        ct_ok = expected_content_type.lower() in actual_ct.lower()
        results.append(
            AssertionResult(
                name="Content-Type",
                passed=ct_ok,
                expected=expected_content_type,
                actual=actual_ct or "missing",
                message=(
                    f"Content-Type '{actual_ct}' contains '{expected_content_type}'."
                    if ct_ok
                    else f"Expected Content-Type containing '{expected_content_type}', got '{actual_ct or 'missing'}'."
                ),
            )
        )

    for assertion in json_assertions or []:
        if not is_json_body:
            results.append(
                AssertionResult(
                    name=f"JSON: {assertion.field}",
                    passed=False,
                    expected=assertion.expected,
                    actual="non-JSON response",
                    message="Response body is not valid JSON.",
                )
            )
            continue

        found, actual_val = _extract_json_path(parsed_body, assertion.field)
        matched = found and actual_val == assertion.expected
        results.append(
            AssertionResult(
                name=f"JSON: {assertion.field}",
                passed=matched,
                expected=assertion.expected,
                actual=actual_val if found else "<missing>",
                message=(
                    f"Field '{assertion.field}' matched {assertion.expected!r}."
                    if matched
                    else f"Expected '{assertion.field}' == {assertion.expected!r}, got {actual_val if found else '<missing>'!r}."
                ),
            )
        )

    return results

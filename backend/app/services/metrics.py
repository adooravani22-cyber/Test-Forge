"""Latency and throughput metric calculations for load testing."""

import math
import statistics

from app.schemas.testing import LatencyMetrics


def calculate_percentile(sorted_values: list[float], percentile: float) -> float:
    """Compute linear-interpolated percentile from a pre-sorted list of floats."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return round(sorted_values[0], 2)

    rank = (percentile / 100.0) * (len(sorted_values) - 1)
    lower = math.floor(rank)
    upper = math.ceil(rank)
    if lower == upper:
        return round(sorted_values[lower], 2)

    weight = rank - lower
    interpolated = sorted_values[lower] + weight * (
        sorted_values[upper] - sorted_values[lower]
    )
    return round(interpolated, 2)


def compute_latency_metrics(
    *,
    latencies_ms: list[float],
    successful_requests: int,
    failed_requests: int,
    total_duration_seconds: float,
) -> LatencyMetrics:
    """Calculate summary latency and throughput metrics."""
    total_requests = successful_requests + failed_requests
    sorted_latencies = sorted(latencies_ms)

    avg_ms = round(statistics.mean(sorted_latencies), 2) if sorted_latencies else 0.0
    min_ms = round(sorted_latencies[0], 2) if sorted_latencies else 0.0
    max_ms = round(sorted_latencies[-1], 2) if sorted_latencies else 0.0
    median_ms = round(statistics.median(sorted_latencies), 2) if sorted_latencies else 0.0
    p95_ms = calculate_percentile(sorted_latencies, 95.0)

    rps = (
        round(total_requests / total_duration_seconds, 2)
        if total_duration_seconds > 0
        else 0.0
    )
    error_pct = (
        round((failed_requests / total_requests) * 100.0, 2)
        if total_requests > 0
        else 0.0
    )

    return LatencyMetrics(
        total_requests=total_requests,
        successful_requests=successful_requests,
        failed_requests=failed_requests,
        avg_response_ms=avg_ms,
        min_response_ms=min_ms,
        max_response_ms=max_ms,
        median_response_ms=median_ms,
        p95_response_ms=p95_ms,
        requests_per_second=rps,
        error_percentage=error_pct,
    )

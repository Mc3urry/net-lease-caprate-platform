"""Prometheus metrics + request instrumentation (M3)."""
from __future__ import annotations
import time
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.requests import Request
from starlette.responses import Response

REQUESTS = Counter("http_requests_total", "HTTP requests",
                   ["method", "path", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Request latency (s)",
                    ["path"])
PREDICTIONS = Counter("caprate_predictions_total", "Cap-rate predictions served")
MATCHES = Counter("exchange_1031_matches_total", "1031 match requests served")


async def metrics_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    path = request.scope.get("route").path if request.scope.get("route") else request.url.path
    LATENCY.labels(path).observe(time.perf_counter() - start)
    REQUESTS.labels(request.method, path, response.status_code).inc()
    return response


def metrics_endpoint() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

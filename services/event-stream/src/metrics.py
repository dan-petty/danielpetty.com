"""Prometheus series of the service. This module defines the series and starts nothing.

The series are in the default registry of prometheus_client. The lifespan in
src.main serves that registry on METRICS_PORT with start_http_server.
"""

from prometheus_client import Counter, Gauge

GITHUB_SOURCE = "github"

HARVEST_LAST_SUCCESS = Gauge(
    "event_stream_harvest_last_success_timestamp_seconds",
    "Unix time of the last good harvest of the source; 0 until the first good harvest.",
    ["source"],
)
HARVEST_FAILURES = Counter(
    "event_stream_harvest_failures_total",
    "Harvests of the source that failed, and failed searches for pull request titles.",
    ["source"],
)
SSE_CLIENTS = Gauge(
    "event_stream_sse_clients",
    "Open Server-Sent Events streams.",
)

"""
Instrumented HTTP server using prometheus_client.

Metrics exposed:
  - http_requests_total          (Counter)   — total requests by method + path + status
  - http_active_requests         (Gauge)     — currently in-flight requests
  - http_request_duration_seconds (Histogram) — request latency by method + path

Run:
    python server.py

Then visit:
    http://localhost:8080/         → home page
    http://localhost:8080/slow     → simulates a slow endpoint (~0.5s)
    http://localhost:8080/error    → returns a 500
    http://localhost:8080/metrics  → Prometheus scrape endpoint
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
from prometheus_client import (
    Counter,
    Gauge,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST,
)
import time

# ── Metric definitions ────────────────────────────────────────────────────────

# Counter: ever-increasing count of completed requests.
# Labels let you slice by method, path, and HTTP status code.
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests handled",
    ["method", "path", "status_code"],
)

# Gauge: a value that goes up AND down.
# Tracks how many requests are currently being processed right now.
ACTIVE_REQUESTS = Gauge(
    "http_active_requests",
    "Number of HTTP requests currently being processed",
)

# Histogram: records the distribution of request durations.
# Automatically creates _bucket, _sum, and _count series.
# The buckets below are in seconds — tune them to your expected latency range.
REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
    buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
)

# ── Request handler ───────────────────────────────────────────────────────────

class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        # Normalize path — strip query string for label cleanliness
        path = self.path.split("?")[0]

        # Gauge goes up when we start, down when we finish (even on error)
        ACTIVE_REQUESTS.inc()

        # Histogram.time() returns a context manager that records duration
        with REQUEST_DURATION.labels(method="GET", path=path).time():
            status = self._route(path)

        # Counter records the completed request with its final status code
        REQUEST_COUNT.labels(method="GET", path=path, status_code=status).inc()

        ACTIVE_REQUESTS.dec()

    def _route(self, path):
        """Dispatch to the right handler. Returns the HTTP status code used."""
        if path == "/":
            return self._home()
        elif path == "/slow":
            return self._slow()
        elif path == "/error":
            return self._error()
        elif path == "/metrics":
            return self._metrics()
        else:
            return self._not_found()

    # ── Endpoint handlers ─────────────────────────────────────────────────────

    def _home(self):
        body = (
            b"<h2>Instrumented server</h2>"
            b"<ul>"
            b"<li><a href='/slow'>/slow</a> - 0.5 s delay</li>"
            b"<li><a href='/error'>/error</a> - returns 500</li>"
            b"<li><a href='/metrics'>/metrics</a> - Prometheus scrape endpoint</li>"
            b"</ul>"
        )
        self._send(200, "text/html", body)
        return 200

    def _slow(self):
        time.sleep(0.5)   # simulate work — shows up clearly in histogram buckets
        self._send(200, "text/plain", b"That was slow!")
        return 200

    def _error(self):
        self._send(500, "text/plain", b"Something went wrong.")
        return 500

    def _metrics(self):
        # generate_latest() returns the full Prometheus text exposition format
        output = generate_latest()
        self._send(200, CONTENT_TYPE_LATEST, output)
        return 200

    def _not_found(self):
        self._send(404, "text/plain", b"Not found.")
        return 404

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _send(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        # Override to add timestamp prefix to server logs
        print(f"[{self.log_date_time_string()}] {fmt % args}")


# ── Threaded server ───────────────────────────────────────────────────────────

class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """Handles each request in its own thread so /slow doesn't block others."""
    daemon_threads = True


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    addr = ("", 3030)
    server = ThreadedHTTPServer(addr, Handler)
    print("Server running on http://localhost:3030")
    print("Metrics at   http://localhost:3030/metrics")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
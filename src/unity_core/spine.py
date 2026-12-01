"""Local loopback memory spine ledger and lightweight HTTP status server."""

from __future__ import annotations

import json
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .config import MeshConfig


class SpineLedger:
    """Thread-safe append-only JSONL ledger for node events and state facts."""

    def __init__(self, ledger_path: str | Path) -> None:
        self.path = Path(ledger_path)
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.touch()

    def append(self, event_type: str, data: dict[str, Any], *, source: str) -> dict[str, Any]:
        record = {
            "ts": int(time.time()),
            "type": event_type,
            "source": source,
            "data": data,
        }
        line = json.dumps(record, separators=(",", ":"), sort_keys=True) + "\n"
        with self._lock:
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(line)
        return record

    def recent(self, limit: int = 25) -> list[dict[str, Any]]:
        with self._lock:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        items: list[dict[str, Any]] = []
        for raw in lines[-limit:]:
            if raw.strip():
                items.append(json.loads(raw))
        return items

    def count(self) -> int:
        with self._lock:
            return sum(1 for ln in self.path.read_text(encoding="utf-8").splitlines() if ln.strip())


def build_spine_server(config: MeshConfig, ledger: SpineLedger) -> ThreadingHTTPServer:
    """Construct a loopback-bound HTTP server exposing /health and /api/macro-state."""

    class SpineHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: HTTPStatus, body: dict[str, Any]) -> None:
            raw = json.dumps(body, indent=2).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "ok",
                        "node_id": config.node_id,
                        "role": config.role,
                        "protocol": config.protocol_version,
                        "ledger_entries": ledger.count(),
                    },
                )
                return

            if self.path in ("/api/macro-state", "/api/federation/macro-state"):
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "cluster": config.cluster_name,
                        "node_id": config.node_id,
                        "peers": [p.node_id for p in config.peers],
                        "recent_events": ledger.recent(limit=20),
                    },
                )
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    return ThreadingHTTPServer((config.bind_host, config.spine_port), SpineHandler)

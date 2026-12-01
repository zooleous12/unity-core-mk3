"""Outbound-only node relay client for peer discovery and health heartbeats."""

from __future__ import annotations

import json
import socket
import time
import urllib.error
import urllib.request
from typing import Any

from .config import MeshConfig


def resolve_discovery_host(config: MeshConfig) -> list[str]:
    """Resolve configured discovery DNS record for peer announcements."""
    try:
        _, _, addresses = socket.gethostbyname_ex(config.discovery_dns)
        return addresses
    except OSError:
        return []


def send_heartbeat(config: MeshConfig, *, ledger_count: int = 0) -> dict[str, Any]:
    """Send an explicit outbound heartbeat payload to the configured relay URL."""
    payload = {
        "cluster": config.cluster_name,
        "node_id": config.node_id,
        "role": config.role,
        "protocol": config.protocol_version,
        "ledger_entries": ledger_count,
        "timestamp": int(time.time()),
    }
    encoded = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        config.relay_url,
        data=encoded,
        headers={
            "Content-Type": "application/json",
            "User-Agent": f"unity-core-mk3/{config.protocol_version}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=config.relay_timeout_sec) as resp:
            return {
                "ok": True,
                "status_code": resp.status,
                "relay_url": config.relay_url,
            }
    except urllib.error.URLError as exc:
        return {
            "ok": False,
            "error": str(exc.reason),
            "relay_url": config.relay_url,
        }

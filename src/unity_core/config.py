"""Configuration loader for Unity Core MK3 mesh topology and runtime settings."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PeerConfig:
    """Static peer node definition."""

    node_id: str
    role: str
    address: str
    sync_interval_sec: int = 30


@dataclass(frozen=True)
class MeshConfig:
    """Resolved runtime configuration for a Unity Core MK3 node."""

    cluster_name: str = "unity-mk3-mesh"
    protocol_version: str = "3.1"
    node_id: str = "node-primary-01"
    role: str = "write-spine"
    bind_host: str = "127.0.0.1"
    spine_port: int = 4004
    ledger_path: str = "data/spine_ledger.jsonl"
    relay_url: str = "https://relay.unity-mesh.example/v3/heartbeat"
    discovery_dns: str = "discovery.unity-mesh.example"
    relay_timeout_sec: int = 5
    telemetry_enabled: bool = False
    archive_bucket: str = "unity-mk3-snapshots"
    peers: list[PeerConfig] = field(default_factory=list)


def _strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def _parse_simple_yaml(raw_text: str) -> dict[str, Any]:
    """Minimal indentation-aware YAML subset parser for mesh.yaml."""
    result: dict[str, Any] = {}
    current_section: str | None = None
    current_peer: dict[str, Any] | None = None

    for raw_line in raw_text.splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue

        indent = len(line) - len(line.lstrip(" "))
        stripped = line.strip()

        if indent == 0 and stripped.endswith(":"):
            current_section = stripped[:-1].strip()
            result[current_section] = [] if current_section == "peers" else {}
            current_peer = None
            continue

        if current_section == "peers":
            if stripped.startswith("- "):
                current_peer = {}
                result["peers"].append(current_peer)
                stripped = stripped[2:].strip()
            if current_peer is not None and ":" in stripped:
                key, val = stripped.split(":", 1)
                current_peer[key.strip()] = _strip_quotes(val)
            continue

        if current_section and ":" in stripped:
            key, val = stripped.split(":", 1)
            result[current_section][key.strip()] = _strip_quotes(val)

    return result


def load_config(path: str | Path | None = None) -> MeshConfig:
    """Load MeshConfig from a YAML file with environment variable overrides."""
    parsed: dict[str, Any] = {}
    if path is not None:
        config_path = Path(path)
        if config_path.exists():
            parsed = _parse_simple_yaml(config_path.read_text(encoding="utf-8"))

    cluster = parsed.get("cluster", {})
    node = parsed.get("node", {})
    telemetry = parsed.get("telemetry", {})
    storage = parsed.get("storage", {})

    peers = [
        PeerConfig(
            node_id=p.get("id", "unknown-peer"),
            role=p.get("role", "read-replica"),
            address=p.get("address", ""),
            sync_interval_sec=int(p.get("sync_interval_sec", 30)),
        )
        for p in parsed.get("peers", [])
    ]

    enabled_raw = str(telemetry.get("enabled", "false")).lower()

    return MeshConfig(
        cluster_name=cluster.get("name", "unity-mk3-mesh"),
        protocol_version=cluster.get("protocol_version", "3.1"),
        node_id=os.environ.get("UNITY_NODE_ID", node.get("id", "node-primary-01")),
        role=node.get("role", "write-spine"),
        bind_host=os.environ.get("UNITY_BIND_HOST", node.get("bind_host", "127.0.0.1")),
        spine_port=int(os.environ.get("UNITY_SPINE_PORT", node.get("spine_port", 4004))),
        ledger_path=node.get("ledger_path", "data/spine_ledger.jsonl"),
        relay_url=os.environ.get(
            "UNITY_RELAY_URL",
            telemetry.get("relay_url", "https://relay.unity-mesh.example/v3/heartbeat"),
        ),
        discovery_dns=os.environ.get(
            "UNITY_DISCOVERY_DNS",
            telemetry.get("discovery_dns", "discovery.unity-mesh.example"),
        ),
        relay_timeout_sec=int(telemetry.get("timeout_sec", 5)),
        telemetry_enabled=enabled_raw in ("true", "1", "yes"),
        archive_bucket=os.environ.get(
            "UNITY_ARCHIVE_BUCKET",
            storage.get("archive_bucket", "unity-mk3-snapshots"),
        ),
        peers=peers,
    )

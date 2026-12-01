"""Command-line interface for Unity Core MK3."""

from __future__ import annotations

import argparse
import json
import os
import sys

from .config import load_config
from .envelope import decode_envelope, encode_envelope
from .relay import resolve_discovery_host, send_heartbeat
from .spine import SpineLedger, build_spine_server


def main(argv: list[str] | None = None) -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", default="config/mesh.yaml", help="Path to mesh YAML config")

    parser = argparse.ArgumentParser(
        prog="unity-core",
        description="Unity Core MK3 runtime CLI",
        parents=[common],
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", parents=[common], help="Print resolved node configuration and ledger metrics")
    sub.add_parser("serve", parents=[common], help="Start the local loopback spine HTTP server")
    sub.add_parser("sync", parents=[common], help="Trigger an explicit relay heartbeat and DNS discovery check")

    enc_p = sub.add_parser("encode", parents=[common], help="Encode a JSON payload into an MK3 envelope")
    enc_p.add_argument("--json", dest="json_payload", required=True, help="JSON object string")
    enc_p.add_argument("--priority", default="Z5", help="Routing priority tag")

    dec_p = sub.add_parser("decode", parents=[common], help="Decode and verify an MK3 envelope")
    dec_p.add_argument("token", help="Encoded UMK3 envelope token")

    args = parser.parse_args(argv)
    config = load_config(args.config)
    secret = os.environ.get("UNITY_SIGNING_SECRET", "dev-local-signing-key")

    if args.command == "status":
        ledger = SpineLedger(config.ledger_path)
        print(
            json.dumps(
                {
                    "cluster": config.cluster_name,
                    "node_id": config.node_id,
                    "role": config.role,
                    "bind": f"{config.bind_host}:{config.spine_port}",
                    "ledger_entries": ledger.count(),
                    "peers": [p.node_id for p in config.peers],
                    "relay_url": config.relay_url,
                },
                indent=2,
            )
        )
        return 0

    if args.command == "serve":
        ledger = SpineLedger(config.ledger_path)
        server = build_spine_server(config, ledger)
        print(f"Unity Core MK3 spine listening on http://{config.bind_host}:{config.spine_port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            server.shutdown()
        return 0

    if args.command == "sync":
        ledger = SpineLedger(config.ledger_path)
        addrs = resolve_discovery_host(config)
        result = send_heartbeat(config, ledger_count=ledger.count())
        print(json.dumps({"discovery": addrs, "heartbeat": result}, indent=2))
        return 0 if result["ok"] else 1

    if args.command == "encode":
        payload = json.loads(args.json_payload)
        print(encode_envelope(payload, sender=config.node_id, secret=secret, priority=args.priority))
        return 0

    if args.command == "decode":
        print(json.dumps(decode_envelope(args.token, secret=secret), indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())

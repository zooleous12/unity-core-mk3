"""Unit tests for Unity Core MK3 envelope codec, configuration, and spine ledger."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from unity_core.config import load_config
from unity_core.envelope import EnvelopeError, decode_envelope, encode_envelope
from unity_core.spine import SpineLedger, build_spine_server


class TestEnvelopeCodec(unittest.TestCase):
    def test_roundtrip_preserves_payload(self) -> None:
        secret = "unit-test-secret-key"
        token = encode_envelope(
            {"event": "heartbeat", "seq": 42, "tags": ["mk3", "spine"]},
            sender="node-primary-01",
            secret=secret,
            priority="Z9",
        )
        self.assertTrue(token.startswith("UMK3."))
        decoded = decode_envelope(token, secret=secret)
        self.assertEqual(decoded["sender"], "node-primary-01")
        self.assertEqual(decoded["priority"], "Z9")
        self.assertEqual(decoded["payload"]["seq"], 42)

    def test_wrong_secret_rejected(self) -> None:
        token = encode_envelope({"ok": True}, sender="node-a", secret="secret-a")
        with self.assertRaises(EnvelopeError):
            decode_envelope(token, secret="secret-b")

    def test_tampered_body_rejected(self) -> None:
        token = encode_envelope({"ok": True}, sender="node-a", secret="secret-a")
        tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
        with self.assertRaises(EnvelopeError):
            decode_envelope(tampered, secret="secret-a")


class TestConfigAndSpine(unittest.TestCase):
    def test_load_repo_mesh_config(self) -> None:
        cfg = load_config(Path("config/mesh.yaml"))
        self.assertEqual(cfg.cluster_name, "unity-mk3-mesh")
        self.assertEqual(cfg.bind_host, "127.0.0.1")
        self.assertEqual(cfg.spine_port, 4004)
        self.assertEqual(len(cfg.peers), 2)

    def test_spine_ledger_and_http_health(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            ledger = SpineLedger(Path(tmpdir) / "ledger.jsonl")
            ledger.append("boot", {"ok": True}, source="test-runner")
            self.assertEqual(ledger.count(), 1)

            cfg = load_config(Path("config/mesh.yaml"))
            # Use ephemeral port 0 to avoid clashing with local services
            test_cfg = type(cfg)(**{**cfg.__dict__, "spine_port": 0})
            server = build_spine_server(test_cfg, ledger)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(body["status"], "ok")
                self.assertEqual(body["ledger_entries"], 1)
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()

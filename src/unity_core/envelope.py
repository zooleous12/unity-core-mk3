"""Compressed Base85 + zlib + HMAC-SHA256 envelope codec for MK3 state frames."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
import zlib
from typing import Any

ENVELOPE_PREFIX = "UMK3"


class EnvelopeError(ValueError):
    """Raised when an MK3 envelope fails structural or HMAC verification."""


def _compute_mac(body: bytes, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def encode_envelope(
    payload: dict[str, Any],
    *,
    sender: str,
    secret: str,
    priority: str = "Z5",
) -> str:
    """Serialize, compress, Base85-encode, and sign a JSON payload."""
    frame = {
        "v": "3.1",
        "ts": int(time.time()),
        "sender": sender,
        "priority": priority,
        "payload": payload,
    }
    raw_json = json.dumps(frame, separators=(",", ":"), sort_keys=True).encode("utf-8")
    compressed = zlib.compress(raw_json, level=9)
    encoded_body = base64.b85encode(compressed)
    signature = _compute_mac(encoded_body, secret)
    return f"{ENVELOPE_PREFIX}.{signature}.{encoded_body.decode('ascii')}"


def decode_envelope(token: str, *, secret: str) -> dict[str, Any]:
    """Verify HMAC signature and decode an MK3 compressed envelope."""
    parts = token.strip().split(".", 2)
    if len(parts) != 3 or parts[0] != ENVELOPE_PREFIX:
        raise EnvelopeError("Invalid MK3 envelope header")

    _, provided_mac, body_str = parts
    body_bytes = body_str.encode("ascii")
    expected_mac = _compute_mac(body_bytes, secret)
    if not hmac.compare_digest(provided_mac, expected_mac):
        raise EnvelopeError("Envelope signature verification failed")

    try:
        compressed = base64.b85decode(body_bytes)
        raw_json = zlib.decompress(compressed)
        frame = json.loads(raw_json.decode("utf-8"))
    except Exception as exc:
        raise EnvelopeError(f"Malformed envelope body: {exc}") from exc

    if not isinstance(frame, dict) or "payload" not in frame:
        raise EnvelopeError("Decoded envelope missing payload field")
    return frame

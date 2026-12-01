# Unity Core MK3 Architecture

## Topology

Unity Core MK3 separates the **write spine** from **read replicas** and **compute spokes**. All local services bind exclusively to `127.0.0.1`, while inter-node synchronization uses outbound-only heartbeats and signed envelopes.

```mermaid
flowchart LR
    Primary["Primary Node (Write Spine :4004)"] -->|Signed UMK3 Envelopes| Relay["Relay Endpoint"]
    Replica["Replica Node (Read-Only :14004)"] -->|Macro-State Pull| Primary
    Spoke["Compute Spoke (:4014)"] -->|Outbound Heartbeat| Relay
    Primary --> Ledger[("Append-Only JSONL Ledger")]
```

## Envelope Format (`UMK3`)

Every message crossing node boundaries is serialized with sorted keys, compressed with `zlib` (level 9), Base85-encoded, and signed with HMAC-SHA256:

```text
UMK3.<hex-hmac-sha256>.<base85(zlib(json))>
```

### Design Properties
- **Compactness:** High compression ratio on repetitive JSON event payloads.
- **Integrity:** Constant-time HMAC verification rejects tampered or corrupted frames before decompression.
- **Zero external dependencies:** Runs on stock Python 3.11+ standard library.

## Port Allocation Convention

| Service | Default Bind | Purpose |
|---|---|---|
| Write Spine | `127.0.0.1:4004` | Primary ledger writes, `/health`, `/api/macro-state` |
| Read Replica | `127.0.0.1:14004` | Read-only macro-state mirror |
| Compute Spoke | `127.0.0.1:4014` | Stateless worker orchestration |

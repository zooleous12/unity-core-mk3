# Unity Core MK3

Distributed local-first mesh spine, compressed envelope codec, and node relay runtime for multi-agent workstation coordination.

## Overview

`unity-core-mk3` implements the third-generation transport and state-replication core:

- **Memory Spine (`unity_core.spine`)**: Append-only JSONL ledger with local loopback HTTP health and macro-state endpoints (`127.0.0.1:4004`).
- **Envelope Codec (`unity_core.envelope`)**: Deterministic zlib + Base85 framing with HMAC-SHA256 integrity verification for compact cross-node payloads.
- **Node Relay (`unity_core.relay`)**: Outbound-only heartbeat and replication forwarder for peer node discovery and snapshot synchronization.
- **CLI (`unity_core.cli`)**: Lightweight operational tooling for envelope verification, config inspection, and local health checks.

## Quick Start

```bash
python3 -m unittest discover -s tests -v
python3 -m unity_core.cli status --config config/mesh.yaml
python3 -m unity_core.cli serve --config config/mesh.yaml
```

## Configuration

Copy `.env.example` to `.env` and update node endpoints in `config/mesh.yaml` for your environment. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/RUNBOOK.md](docs/RUNBOOK.md) for deployment details and port conventions.

## License

MIT

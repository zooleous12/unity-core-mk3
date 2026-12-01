# Operations Runbook — Unity Core MK3

## 1. Local Verification

Run the test suite and verify resolved configuration before starting the spine:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m unity_core.cli status --config config/mesh.yaml
```

## 2. Starting the Write Spine

```bash
PYTHONPATH=src python3 -m unity_core.cli serve --config config/mesh.yaml
```

Verify health on loopback:

```bash
curl -fsS http://127.0.0.1:4004/health
curl -fsS http://127.0.0.1:4004/api/macro-state
```

## 3. Relay & Archive Configuration

1. Populate `config/mesh.yaml` (`telemetry.relay_url` and `telemetry.discovery_dns`) with your deployment endpoints.
2. Place snapshot archive credentials in `config/archive_profile.json` or export `UNITY_ARCHIVE_ACCESS_KEY_ID` and `UNITY_ARCHIVE_SECRET_ACCESS_KEY`.
3. Run a one-shot relay probe:

```bash
PYTHONPATH=src python3 -m unity_core.cli sync --config config/mesh.yaml
```

## 4. Incident & Rotation Checklist

- Rotate `UNITY_SIGNING_SECRET` across primary and replica nodes simultaneously.
- Confirm `bind_host` remains `127.0.0.1` on all developer workstations.
- Archive `data/spine_ledger.jsonl` before rotating storage profiles.

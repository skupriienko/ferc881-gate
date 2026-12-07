# US FERC eForms XBRL & Order 881 TROLIE Gate (`ferc-xbrl-order881-gate`)

[![OSS License](https://img.shields.io/static/v1?label=OSS%20License&message=Apache-2.0&color=blue)](LICENSE)
[![Commercial License](https://img.shields.io/static/v1?label=Commercial&message=Enterprise&color=purple)](LICENSE-COMMERCIAL.md)
[![Python](https://img.shields.io/static/v1?label=Python&message=3.11%2B&color=blue)](pyproject.toml)

Zero-dependency pre-flight validator for **US FERC eForms XBRL** filings (**Form 1, 2, 6, 60, 714**) and **FERC Order 881 TROLIE** Ambient-Adjusted Transmission Line Rating (**AAR**) schedules.

## Features

- **Zero Third-Party Runtime Dependencies**: Pure Python 3.11+ standard library (`dependencies = []`).
- **FERC eForms XBRL Integrity**:
  - XXE-safe XML parsing (`<!DOCTYPE` / `<!ENTITY` rejected).
  - Validates supported FERC forms (`1`, `1-F`, `2`, `2-A`, `6`, `60`, `714`) and schedule/fact presence.
  - Verifies `context` entity identifier (FERC CID `C\d{6}` or LEI), `period` (`instant` or `startDate`/`endDate` with `end >= start`), `unitRef` resolution for numeric facts, and `decimals` attribute validity.
- **FERC Order 881 TROLIE AAR Gate**:
  - Forecast horizon validation: Order 881 requires at least a **240-hour** (10-day) hourly AAR lookahead (`>= 240` hourly intervals).
  - Limit hierarchy & seasonal emergency limits: `normal <= emergency <= loadDump` (or `normal <= longTermEmergency <= shortTermEmergency <= drasticAction`) for every interval and season.
  - Temperature-to-MVA curve monotonicity: as ambient temperature (`degF` / `degC`) increases, conductor thermal rating (`MVA` / `amps`) must be non-increasing (`rating[i] >= rating[i+1]`).
- **CLI (`ferc-xbrl-order881-gate`)**: `audit`, `validate`, `audit-aar`, `inspect`, `rules`, `selftest`, `version` with `--json`.
- **MCP 2026-07-28 Stdio Server (`ferc-xbrl-order881-gate-mcp`)**: JSON-RPC 2.0 over stdio with 4 MiB frame guard and 5 domain tools.

## Quickstart

```bash
ferc-xbrl-order881-gate selftest --json
ferc-xbrl-order881-gate audit path/to/form1.xml --json
ferc-xbrl-order881-gate audit-aar path/to/trolie_aar.json --json
ferc-xbrl-order881-gate rules --json
ferc-xbrl-order881-gate-mcp
```

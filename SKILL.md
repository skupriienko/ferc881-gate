---
name: ferc-xbrl-order881-gate
description: Zero-dependency US FERC eForms XBRL (Form 1/2/6/60/714) and FERC Order 881 TROLIE Ambient-Adjusted Transmission Line Rating (AAR) pre-flight gate with CLI and MCP 2026-07-28 stdio server.
---

# `ferc-xbrl-order881-gate`

Pre-flight validator for US FERC eForms XBRL filings (Form 1, 2, 6, 60, 714) and FERC Order 881 TROLIE AAR/seasonal rating JSON payloads.

## CLI Usage

```bash
ferc-xbrl-order881-gate audit path/to/filing.xml --json
ferc-xbrl-order881-gate audit-aar path/to/trolie_aar.json --json
ferc-xbrl-order881-gate inspect path/to/filing.xml --json
ferc-xbrl-order881-gate rules --json
ferc-xbrl-order881-gate selftest --json
ferc-xbrl-order881-gate version --json
```

## MCP Server (`2026-07-28` stdio JSON-RPC 2.0)

Start via `ferc-xbrl-order881-gate-mcp` (4 MiB frame guard). Exposed tools:
- `ferc_audit_eforms_xbrl`: Validate FERC eForms XBRL (Form 1/2/6/60/714) context, unit, and fact integrity.
- `ferc_audit_order881_aar`: Validate FERC Order 881 TROLIE AAR forecast horizon, seasonal emergency limits, and temperature curve monotonicity.
- `ferc_check_temp_curve`: Validate a temperature-to-MVA rating curve for strict non-increasing monotonicity.
- `ferc_inspect_eforms_xbrl`: Inspect form type, entity CID, contexts, units, and fact counts.
- `ferc_list_rules`: List deterministic FERC eForms and Order 881 validation rules.

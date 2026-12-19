# `ferc881-gate`

![Version](https://img.shields.io/badge/version-1.0.1-blue)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/downloads/)

**FERC eForms XBRL & Order 881 TROLIE AAR Gate** — Prevent FERC eForms XBRL rejections and Order 881 transmission-rating compliance gaps. Validates Form 1/2/6/60/714 filings and TROLIE Ambient-Adjusted Rating (AAR) 240-hour horizon curves.

## Why This Exists

Electric utilities and transmission operators risk FERC eCollection rejections and Order 881 audit findings when XBRL filings miss taxonomy facts or TROLIE AAR curves drop below the 240-hour forecast horizon or violate monotonicity.

## Quickstart & Verified Examples

Install editable or from source in Python 3.11+:

```bash
pip install -e .
ferc881-gate selftest --json
python examples/quickstart.py
```

Key capabilities:

- **Zero Runtime Python Dependencies:** Runs on Python `>=3.11` standard library.
- **Deterministic Validation:** Repeatable pass/fail outputs suited for CI/CD gates and pre-flight audits.
- **MCP Server (`ferc881-gate-mcp`):** Exposes deterministic validation tools over stdio MCP.

## Technical Architecture & Specialist Reference

See [docs/spec.md](docs/spec.md) for the full technical specification, schema rules, and exit codes.

- `src/ferc881_gate/__init__.py`: Public Python API (13 exported symbols).
- `src/ferc881_gate/cli.py`: CLI entrypoint supporting `audit-aar, inspect, rules, selftest, version` subcommands.
- `src/ferc881_gate/mcp_server.py`: Stdio MCP server entrypoint (`ferc881-gate-mcp`).
- `examples/quickstart.py`: Runnable end-to-end verification script.
- `tests/`: Unit, integration, property, and mutation/fuzz test suites.

## When NOT to Use

- **Not a FERC eCollection Submitter:** Validates XBRL and TROLIE payloads locally; it does not upload filings to FERC portals.
- **Not a Real-Time EMS/SCADA Engine:** Audits rating curves and horizon rules rather than computing thermal conductor physics.
- **Not a Weather Forecast Provider:** Consumes ambient temperature/rating points supplied by your EMS or weather vendor.

## Maintainer

Serhii Kupriienko (@skupriienko) — https://github.com/skupriienko · https://skupriienko.github.io/

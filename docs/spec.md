# `ferc881-gate` Specification (v1.0.1)

## Overview

Prevent FERC eForms XBRL rejections and Order 881 transmission-rating compliance gaps. Validates Form 1/2/6/60/714 filings and TROLIE Ambient-Adjusted Rating (AAR) 240-hour horizon curves.

## Problem Statement

Electric utilities and transmission operators risk FERC eCollection rejections and Order 881 audit findings when XBRL filings miss taxonomy facts or TROLIE AAR curves drop below the 240-hour forecast horizon or violate monotonicity.

## Public Python API (`ferc881_gate`)

- `FERC_RULES`
- `MIN_ORDER881_HORIZON_HOURS`
- `SUPPORTED_FERC_FORMS`
- `FercEformsValidator`
- `LicenseStatus`
- `Order881TrolieValidator`
- `RuleSpec`
- `Severity`
- `ValidationIssue`
- `ValidationReport`
- `check_license`
- `require_pro_license`
- `validate_temperature_curve`

## CLI Interface

Primary entrypoint: `ferc881-gate`

Subcommands:

- `audit-aar`
- `inspect`
- `rules`
- `selftest`
- `version`

Exit codes:
- `0`: Validation passed or informational command succeeded.
- `1`: Validation failed (errors detected) or invalid arguments.

## MCP Server

Run `ferc881-gate-mcp` for stdio Model Context Protocol integration.

## Security & Determinism

- Zero `#![forbid(unsafe_code)]` violations across Python and Rust sources.
- Zero hardcoded credentials or secret tokens.
- Offline-first deterministic validation by default.

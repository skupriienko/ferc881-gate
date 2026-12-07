"""CLI entrypoint for ferc-xbrl-order881-gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .eforms_xbrl import FercEformsValidator
from .license_guard import check_license
from .models import FERC_RULES, ValidationReport
from .order881_trolie import MIN_ORDER881_HORIZON_HOURS, Order881TrolieValidator

VERSION = "1.0.0"

_SELFTEST_XBRL = """<?xml version="1.0" encoding="UTF-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:ferc="http://ferc.gov/form1">
  <xbrli:context id="c_2025">
    <xbrli:entity><xbrli:identifier scheme="http://www.ferc.gov/CID">C000123</xbrli:identifier></xbrli:entity>
    <xbrli:period><xbrli:startDate>2025-01-01</xbrli:startDate><xbrli:endDate>2025-12-31</xbrli:endDate></xbrli:period>
  </xbrli:context>
  <xbrli:unit id="u_usd"><xbrli:measure>iso4217:USD</xbrli:measure></xbrli:unit>
  <ferc:FormType contextRef="c_2025">1</ferc:FormType>
  <ferc:TransmissionPlantInService contextRef="c_2025" unitRef="u_usd" decimals="0">
    150000000
  </ferc:TransmissionPlantInService>
</xbrli:xbrl>
"""


def _run_selftest() -> dict[str, Any]:
    xbrl_val = FercEformsValidator()
    xbrl_ok = xbrl_val.validate_xml_bytes(_SELFTEST_XBRL.encode("utf-8")).valid
    bad_xbrl = _SELFTEST_XBRL.replace('contextRef="c_2025" unitRef="u_usd"', 'contextRef="c_MISSING" unitRef="u_usd"')
    xbrl_fail = not xbrl_val.validate_xml_bytes(bad_xbrl.encode("utf-8")).valid

    aar_val = Order881TrolieValidator()
    valid_aar = {
        "segment_id": "SEG-345KV-01",
        "hourly_ratings": [{"normal": 400.0, "emergency": 460.0, "load_dump": 510.0}] * MIN_ORDER881_HORIZON_HOURS,
        "seasonal_ratings": {
            "summer": {"normal": 380.0, "emergency": 440.0, "load_dump": 490.0},
            "winter": {"normal": 450.0, "emergency": 510.0, "load_dump": 560.0},
        },
        "temperature_curve": [
            {"temp_f": 32.0, "rating_mva": 450.0},
            {"temp_f": 68.0, "rating_mva": 410.0},
            {"temp_f": 95.0, "rating_mva": 370.0},
        ],
    }
    aar_ok = aar_val.validate_aar_payload(valid_aar).valid
    bad_aar = dict(valid_aar)
    bad_aar["hourly_ratings"] = valid_aar["hourly_ratings"][:100]  # type: ignore[index]
    aar_fail = not aar_val.validate_aar_payload(bad_aar).valid

    all_ok = xbrl_ok and xbrl_fail and aar_ok and aar_fail
    return {
        "ok": all_ok,
        "checks": {
            "eforms_xbrl_pass": xbrl_ok,
            "eforms_orphan_ctx_caught": xbrl_fail,
            "order881_aar_pass": aar_ok,
            "order881_short_horizon_caught": aar_fail,
        },
        "version": VERSION,
    }


def _print_report(report: ValidationReport, *, as_json: bool) -> int:
    if as_json:
        print(report.to_json(indent=2))
    else:
        status = "PASS" if report.valid else "FAIL"
        print(
            f"[{status}] mode={report.mode} items={report.items_checked} "
            f"errors={report.error_count} ({report.elapsed_ms} ms)"
        )
        for issue in report.issues:
            print(f"  - {issue.severity.value} [{issue.code}] {issue.location}: {issue.message}")
    return 0 if report.valid else 1


def main(argv: list[str] | None = None) -> int:
    """Run the FERC eForms XBRL & Order 881 TROLIE CLI."""
    parser = argparse.ArgumentParser(
        prog="ferc-xbrl-order881-gate",
        description="US FERC eForms XBRL & Order 881 TROLIE AAR Pre-Flight Gate",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd_name in ("audit", "validate"):
        p_cmd = sub.add_parser(cmd_name, help="Audit/validate a FERC eForms XBRL XML file")
        p_cmd.add_argument("xml_path", type=Path, help="Path to FERC eForms XBRL file")
        p_cmd.add_argument("--json", action="store_true", help="Output JSON report")

    p_aar = sub.add_parser("audit-aar", help="Audit a FERC Order 881 TROLIE AAR JSON file")
    p_aar.add_argument("json_path", type=Path, help="Path to TROLIE AAR JSON file")
    p_aar.add_argument("--json", action="store_true", help="Output JSON report")

    p_inspect = sub.add_parser("inspect", help="Inspect a FERC eForms XBRL XML file")
    p_inspect.add_argument("xml_path", type=Path, help="Path to FERC eForms XBRL file")
    p_inspect.add_argument("--json", action="store_true", help="Output JSON summary")

    p_rules = sub.add_parser("rules", help="List FERC eForms & Order 881 validation rules")
    p_rules.add_argument("--json", action="store_true", help="Output JSON rules catalog")

    p_selftest = sub.add_parser("selftest", help="Run built-in deterministic self-test")
    p_selftest.add_argument("--json", action="store_true", help="Output JSON self-test result")

    p_version = sub.add_parser("version", help="Show version and license status")
    p_version.add_argument("--json", action="store_true", help="Output JSON version info")

    args = parser.parse_args(argv)

    if args.command in ("audit", "validate"):
        report = FercEformsValidator().validate_xml_file(args.xml_path)
        return _print_report(report, as_json=bool(args.json))

    if args.command == "audit-aar":
        report = Order881TrolieValidator().validate_json_file(args.json_path)
        return _print_report(report, as_json=bool(args.json))

    if args.command == "inspect":
        summary = FercEformsValidator().inspect_xml_bytes(args.xml_path.read_bytes())
        if args.json:
            print(json.dumps(summary, indent=2))
        else:
            print(
                f"valid_xbrl={summary.get('valid_xbrl')} form={summary.get('form_type')} "
                f"facts={summary.get('facts_count', 0)}"
            )
        return 0 if summary.get("valid_xbrl") else 1

    if args.command == "rules":
        if args.json:
            print(json.dumps({"rule_count": len(FERC_RULES), "rules": FERC_RULES}, indent=2))
        else:
            for rule in FERC_RULES:
                print(f"  - [{rule['code']}] ({rule['ref']}, {rule['scope']}): {rule['description']}")
        return 0

    if args.command == "selftest":
        st = _run_selftest()
        if args.json:
            print(json.dumps(st, indent=2))
        else:
            print(f"selftest={'PASS' if st['ok'] else 'FAIL'} checks={st['checks']}")
        return 0 if st["ok"] else 1

    if args.command == "version":
        lic = check_license()
        payload = {"name": "ferc-xbrl-order881-gate", "version": VERSION, "license": lic.to_dict()}
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            print(f"ferc-xbrl-order881-gate {VERSION} ({lic.tier})")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())

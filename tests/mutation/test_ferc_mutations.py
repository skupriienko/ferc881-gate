"""Mutation tests verifying FERC eForms XBRL & Order 881 TROLIE defects are caught."""

from __future__ import annotations

import pytest
from conftest import VALID_EFORMS_XBRL, build_valid_aar_payload

from ferc_xbrl_order881_gate import FercEformsValidator, Order881TrolieValidator


@pytest.mark.parametrize(
    ("target", "replacement", "expected_code"),
    [
        ("C000123", "BAD_CID", "INVALID_FERC_CID"),
        ("2025-12-31", "2024-01-01", "INVALID_PERIOD_CHRONOLOGY"),
        (">1<", ">999<", "UNSUPPORTED_FERC_FORM"),
        ('contextRef="c_2025" unitRef="u_usd"', 'contextRef="c_ORPHAN" unitRef="u_usd"', "ORPHAN_CONTEXT_REF"),
        ('unitRef="u_usd"', 'unitRef="u_MISSING"', "ORPHAN_UNIT_REF"),
        ("150000000", "NOT_A_NUMBER", "NON_NUMERIC_UNIT_FACT"),
    ],
)
def test_mutation_eforms_xbrl_defects_caught(target: str, replacement: str, expected_code: str) -> None:
    mutated = VALID_EFORMS_XBRL.replace(target, replacement, 1)
    report = FercEformsValidator().validate_xml_bytes(mutated.encode("utf-8"))
    assert report.valid is False
    assert any(issue.code == expected_code for issue in report.issues)


def test_mutation_order881_limit_and_temp_curve_defects_caught() -> None:
    validator = Order881TrolieValidator()

    # Emergency < Normal
    bad_hier = build_valid_aar_payload()
    bad_hier["hourly_ratings"][0] = {"normal": 500.0, "emergency": 450.0, "load_dump": 510.0}
    rep1 = validator.validate_aar_payload(bad_hier)
    assert rep1.valid is False
    assert any(i.code == "INVALID_RATING_HIERARCHY" for i in rep1.issues)

    # Seasonal LoadDump < Emergency
    bad_season = build_valid_aar_payload()
    bad_season["seasonal_ratings"]["summer"] = {"normal": 380.0, "emergency": 440.0, "load_dump": 420.0}
    rep2 = validator.validate_aar_payload(bad_season)
    assert rep2.valid is False
    assert any(i.code == "INVALID_RATING_HIERARCHY" for i in rep2.issues)

    # Non-monotonic temperature curve
    bad_curve = build_valid_aar_payload()
    bad_curve["temperature_curve"] = [
        {"temp_f": 32.0, "rating_mva": 400.0},
        {"temp_f": 80.0, "rating_mva": 450.0},
    ]
    rep3 = validator.validate_aar_payload(bad_curve)
    assert rep3.valid is False
    assert any(i.code == "NON_MONOTONIC_TEMP_CURVE" for i in rep3.issues)

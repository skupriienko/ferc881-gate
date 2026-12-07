"""Property-based tests for FERC forms, Order 881 horizon, and temperature curves."""

from __future__ import annotations

from conftest import VALID_EFORMS_XBRL, build_valid_aar_payload

from ferc_xbrl_order881_gate import (
    SUPPORTED_FERC_FORMS,
    FercEformsValidator,
    Order881TrolieValidator,
    validate_temperature_curve,
)


def test_property_all_supported_ferc_forms_accepted() -> None:
    validator = FercEformsValidator()
    for form in sorted(SUPPORTED_FERC_FORMS):
        xml = VALID_EFORMS_XBRL.replace(">1<", f">{form}<", 1)
        report = validator.validate_xml_bytes(xml.encode("utf-8"))
        assert report.valid is True
        assert report.metadata["form_type"] == form


def test_property_aar_horizon_threshold_at_240_hours() -> None:
    validator = Order881TrolieValidator()
    base = build_valid_aar_payload()
    for horizon in (0, 24, 168, 239, 240, 241):
        payload = dict(base)
        payload["hourly_ratings"] = [{"normal": 400.0, "emergency": 460.0, "load_dump": 510.0}] * horizon
        report = validator.validate_aar_payload(payload)
        assert report.valid is (horizon >= 240)


def test_property_decreasing_temp_curves_always_pass() -> None:
    for slope in (1.0, 2.5, 5.0):
        pts = [{"temp_f": float(t), "rating_mva": max(50.0, 600.0 - slope * t)} for t in range(0, 110, 10)]
        ok, _ = validate_temperature_curve(pts)
        assert ok is True

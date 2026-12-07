"""Unit tests for FERC eForms XBRL, Order 881 TROLIE AAR, and license_guard."""

from __future__ import annotations

import hashlib
import hmac

from conftest import VALID_EFORMS_XBRL, build_valid_aar_payload

from ferc_xbrl_order881_gate import (
    FercEformsValidator,
    Order881TrolieValidator,
    check_license,
    require_pro_license,
    validate_temperature_curve,
)


def test_valid_eforms_xbrl_passes_and_inspects() -> None:
    validator = FercEformsValidator()
    report = validator.validate_xml_bytes(VALID_EFORMS_XBRL.encode("utf-8"))
    assert report.valid is True
    assert report.items_checked == 2
    assert report.metadata["form_type"] == "1"

    summary = validator.inspect_xml_bytes(VALID_EFORMS_XBRL.encode("utf-8"))
    assert summary["valid_xbrl"] is True
    assert summary["entity_cids"] == ["C000123"]


def test_valid_order881_aar_passes() -> None:
    report = Order881TrolieValidator().validate_aar_payload(build_valid_aar_payload())
    assert report.valid is True
    assert report.items_checked == 240


def test_temperature_curve_validation() -> None:
    ok, _ = validate_temperature_curve(
        [{"temp_f": 32.0, "rating_mva": 450.0}, {"temp_f": 95.0, "rating_mva": 370.0}]
    )
    assert ok is True
    bad, _ = validate_temperature_curve(
        [{"temp_f": 32.0, "rating_mva": 370.0}, {"temp_f": 95.0, "rating_mva": 450.0}]
    )
    assert bad is False


def test_license_guard_enforcement() -> None:
    assert check_license(enforce=False).valid is True
    assert check_license(token="", enforce=True).valid is False

    secret = "ferc-test-secret"
    payload = "iso:grid-op"
    sig = hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    status = require_pro_license(token=f"{payload}.{sig}", signing_secret=secret, enforce=True)
    assert status.valid is True
    assert status.tier == "commercial_enterprise"

"""Shared fixtures for 5-tier FERC eForms XBRL & Order 881 TROLIE test suite."""

from __future__ import annotations

from typing import Any

from ferc_xbrl_order881_gate import MIN_ORDER881_HORIZON_HOURS

VALID_EFORMS_XBRL = """<?xml version="1.0" encoding="UTF-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:ferc="http://ferc.gov/form1">
  <xbrli:context id="c_2025">
    <xbrli:entity>
      <xbrli:identifier scheme="http://www.ferc.gov/CID">C000123</xbrli:identifier>
    </xbrli:entity>
    <xbrli:period>
      <xbrli:startDate>2025-01-01</xbrli:startDate>
      <xbrli:endDate>2025-12-31</xbrli:endDate>
    </xbrli:period>
  </xbrli:context>
  <xbrli:unit id="u_usd">
    <xbrli:measure>iso4217:USD</xbrli:measure>
  </xbrli:unit>
  <ferc:FormType contextRef="c_2025">1</ferc:FormType>
  <ferc:TransmissionPlantInService contextRef="c_2025" unitRef="u_usd" decimals="0">
    150000000
  </ferc:TransmissionPlantInService>
</xbrli:xbrl>
"""


def build_valid_aar_payload() -> dict[str, Any]:
    """Build a valid 240-hour FERC Order 881 TROLIE AAR payload."""
    return {
        "segment_id": "SEG-345KV-ALPHA",
        "hourly_ratings": [
            {"normal": 400.0, "emergency": 460.0, "load_dump": 510.0}
            for _ in range(MIN_ORDER881_HORIZON_HOURS)
        ],
        "seasonal_ratings": {
            "summer": {"normal": 380.0, "emergency": 440.0, "load_dump": 490.0},
            "winter": {"normal": 450.0, "emergency": 510.0, "load_dump": 560.0},
        },
        "temperature_curve": [
            {"temp_f": 20.0, "rating_mva": 480.0},
            {"temp_f": 50.0, "rating_mva": 430.0},
            {"temp_f": 77.0, "rating_mva": 390.0},
            {"temp_f": 104.0, "rating_mva": 340.0},
        ],
    }

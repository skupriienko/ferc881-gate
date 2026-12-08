"""FERC Order 881 TROLIE Ambient-Adjusted Transmission Line Rating (AAR) validator."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from .models import Severity, ValidationIssue, ValidationReport

MIN_ORDER881_HORIZON_HOURS = 240


def validate_temperature_curve(points: list[dict[str, float]]) -> tuple[bool, str]:
    """Verify temperature-to-rating curve is strictly sorted by temp and non-increasing in rating."""
    if len(points) < 2:
        return False, "Temperature curve must contain at least 2 points."
    try:
        parsed = [(float(p["temp_f"]), float(p["rating_mva"])) for p in points]
    except (KeyError, TypeError, ValueError) as exc:
        return False, f"Invalid temperature curve point: {exc}"

    for idx in range(len(parsed) - 1):
        t0, r0 = parsed[idx]
        t1, r1 = parsed[idx + 1]
        if t1 <= t0:
            return False, f"Temperature points must strictly increase: {t0} -> {t1}."
        if r1 > r0:
            return False, f"Thermal rating must not increase with temperature: {t0}F={r0} -> {t1}F={r1}."
        if r0 <= 0 or r1 <= 0:
            return False, "Thermal ratings must be positive > 0 MVA."
    return True, "Temperature curve is strictly monotonic non-increasing."


class Order881TrolieValidator:
    """Stateless pre-flight validator for FERC Order 881 TROLIE AAR & seasonal ratings."""

    def validate_json_file(self, path: Path | str) -> ValidationReport:
        """Validate a TROLIE AAR JSON file from disk."""
        return self.validate_json_bytes(Path(path).read_bytes())

    def validate_json_bytes(self, payload: bytes) -> ValidationReport:
        """Validate a TROLIE AAR JSON payload in memory."""
        t0 = time.perf_counter()
        try:
            data = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            return ValidationReport(
                valid=False,
                mode="order881_trolie_aar",
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="MALFORMED_JSON",
                        location="trolie_aar.json",
                        message=f"Invalid UTF-8 JSON payload: {exc}",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )
        if not isinstance(data, dict):
            return ValidationReport(
                valid=False,
                mode="order881_trolie_aar",
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="INVALID_AAR_ROOT",
                        location="trolie_aar.json",
                        message="TROLIE AAR payload must be a JSON object.",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )
        return self.validate_aar_payload(data)

    def validate_aar_payload(self, data: dict[str, Any]) -> ValidationReport:
        """Validate a TROLIE AAR dict for 240h horizon, limit hierarchy, seasonal & temp curves."""
        t0 = time.perf_counter()
        issues: list[ValidationIssue] = []

        line_id = str(data.get("segment_id") or data.get("resource_id") or "").strip()
        if not line_id:
            issues.append(
                ValidationIssue(
                    code="MISSING_SEGMENT_ID",
                    location="segment_id",
                    message="TROLIE AAR payload must include non-empty 'segment_id' or 'resource_id'.",
                )
            )

        # 1. Hourly AAR forecast horizon (>= 240 hours per FERC Order 881)
        intervals = data.get("hourly_ratings")
        if not isinstance(intervals, list) or len(intervals) < MIN_ORDER881_HORIZON_HOURS:
            count = len(intervals) if isinstance(intervals, list) else 0
            issues.append(
                ValidationIssue(
                    code="AAR_HORIZON_TOO_SHORT",
                    location="hourly_ratings",
                    value=str(count),
                    message=(
                        f"FERC Order 881 requires >= {MIN_ORDER881_HORIZON_HOURS} hourly AAR intervals; "
                        f"found {count}."
                    ),
                )
            )
        if isinstance(intervals, list):
            for idx, entry in enumerate(intervals):
                if not isinstance(entry, dict):
                    issues.append(
                        ValidationIssue(
                            code="INVALID_INTERVAL_OBJECT",
                            location=f"hourly_ratings[{idx}]",
                            message="Each hourly AAR interval must be a JSON object.",
                        )
                    )
                    continue
                self._check_limit_hierarchy(entry, f"hourly_ratings[{idx}]", issues)

        # 2. Seasonal emergency limits (winter/spring/summer/fall)
        seasonal = data.get("seasonal_ratings")
        if isinstance(seasonal, dict):
            for season, limits in seasonal.items():
                if isinstance(limits, dict):
                    self._check_limit_hierarchy(limits, f"seasonal_ratings.{season}", issues)

        # 3. Temperature-to-MVA curve monotonicity
        temp_curve = data.get("temperature_curve")
        if isinstance(temp_curve, list):
            ok, reason = validate_temperature_curve(temp_curve)
            if not ok:
                issues.append(
                    ValidationIssue(
                        code="NON_MONOTONIC_TEMP_CURVE",
                        location="temperature_curve",
                        message=reason,
                    )
                )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        error_count = sum(1 for i in issues if i.severity == Severity.ERROR)
        warning_count = sum(1 for i in issues if i.severity == Severity.WARNING)
        items_checked = len(intervals) if isinstance(intervals, list) else 0

        return ValidationReport(
            valid=error_count == 0,
            mode="order881_trolie_aar",
            items_checked=items_checked,
            error_count=error_count,
            warning_count=warning_count,
            issues=issues,
            metadata={"segment_id": line_id or None, "horizon_hours": items_checked},
            elapsed_ms=elapsed_ms,
        )

    @staticmethod
    def _check_limit_hierarchy(entry: dict[str, Any], loc: str, issues: list[ValidationIssue]) -> None:
        try:
            normal = float(entry["normal"])
            emergency = float(entry["emergency"])
            load_dump = float(entry["load_dump"])
        except (KeyError, TypeError, ValueError) as exc:
            issues.append(
                ValidationIssue(
                    code="INVALID_RATING_HIERARCHY",
                    location=loc,
                    message=f"Missing or non-numeric normal/emergency/load_dump rating at {loc}: {exc}",
                )
            )
            return

        if normal <= 0 or emergency < normal or load_dump < emergency:
            issues.append(
                ValidationIssue(
                    code="INVALID_RATING_HIERARCHY",
                    location=loc,
                    value=f"{normal}/{emergency}/{load_dump}",
                    message=(
                        f"Rating hierarchy violated at {loc}: "
                        f"expected 0 < normal ({normal}) <= emergency ({emergency}) <= load_dump ({load_dump})."
                    ),
                )
            )

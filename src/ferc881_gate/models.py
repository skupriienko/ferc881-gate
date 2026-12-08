"""Data models and deterministic rule catalog for FERC eForms XBRL & Order 881 TROLIE Gate."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any, TypedDict


class Severity(StrEnum):
    """Validation issue severity."""

    ERROR = "ERROR"
    WARNING = "WARNING"


@dataclass(slots=True)
class ValidationIssue:
    """A single deterministic FERC validation finding."""

    code: str
    location: str
    message: str
    severity: Severity = Severity.ERROR
    value: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize issue to dictionary."""
        data = asdict(self)
        data["severity"] = self.severity.value
        return data


@dataclass(slots=True)
class ValidationReport:
    """Complete pre-flight validation report for FERC eForms XBRL or Order 881 TROLIE AAR."""

    valid: bool
    mode: str
    items_checked: int = 0
    error_count: int = 0
    warning_count: int = 0
    issues: list[ValidationIssue] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    elapsed_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        """Serialize report to dictionary."""
        return {
            "valid": self.valid,
            "mode": self.mode,
            "items_checked": self.items_checked,
            "error_count": self.error_count,
            "warning_count": self.warning_count,
            "issues": [issue.to_dict() for issue in self.issues],
            "metadata": dict(self.metadata),
            "elapsed_ms": self.elapsed_ms,
        }

    def to_json(self, indent: int | None = 2) -> str:
        """Serialize report to JSON."""
        return json.dumps(self.to_dict(), indent=indent)


class RuleSpec(TypedDict):
    """Metadata for a deterministic FERC eForms or Order 881 rule."""

    code: str
    ref: str
    severity: str
    scope: str
    description: str


SUPPORTED_FERC_FORMS = frozenset({"1", "1-F", "2", "2-A", "6", "60", "714"})

FERC_RULES: list[RuleSpec] = [
    {
        "code": "XXE_CONSTRUCT_FORBIDDEN",
        "ref": "CWE-611",
        "severity": "ERROR",
        "scope": "eForms XBRL",
        "description": "XML payload must not contain DOCTYPE or ENTITY declarations.",
    },
    {
        "code": "UNSUPPORTED_FERC_FORM",
        "ref": "FERC eForms Taxonomy",
        "severity": "ERROR",
        "scope": "eForms XBRL",
        "description": "FormType fact must identify one of FERC Forms 1, 1-F, 2, 2-A, 6, 60, or 714.",
    },
    {
        "code": "INVALID_FERC_CID",
        "ref": "FERC eForms CID",
        "severity": "ERROR",
        "scope": "eForms Context",
        "description": "Context entity identifier must be a valid FERC CID (C\\d{6}) or 20-char LEI.",
    },
    {
        "code": "ORPHAN_CONTEXT_REF",
        "ref": "XBRL 2.1",
        "severity": "ERROR",
        "scope": "eForms Fact",
        "description": "Every fact contextRef must resolve to a declared XBRL context id.",
    },
    {
        "code": "ORPHAN_UNIT_REF",
        "ref": "XBRL 2.1",
        "severity": "ERROR",
        "scope": "eForms Fact",
        "description": "Every numeric fact unitRef must resolve to a declared XBRL unit id.",
    },
    {
        "code": "INVALID_PERIOD_CHRONOLOGY",
        "ref": "XBRL 2.1",
        "severity": "ERROR",
        "scope": "eForms Context",
        "description": "Context startDate/endDate must be valid ISO dates with endDate >= startDate.",
    },
    {
        "code": "AAR_HORIZON_TOO_SHORT",
        "ref": "FERC Order 881",
        "severity": "ERROR",
        "scope": "TROLIE AAR",
        "description": "Hourly AAR forecast horizon must cover at least 240 consecutive hours (10 days).",
    },
    {
        "code": "INVALID_RATING_HIERARCHY",
        "ref": "FERC Order 881 / TROLIE",
        "severity": "ERROR",
        "scope": "TROLIE AAR & Seasonal",
        "description": "Ratings must satisfy 0 < normal <= emergency <= loadDump (and LTE <= STE).",
    },
    {
        "code": "NON_MONOTONIC_TEMP_CURVE",
        "ref": "FERC Order 881",
        "severity": "ERROR",
        "scope": "TROLIE Temperature Curve",
        "description": "Thermal line rating must be non-increasing as ambient temperature increases.",
    },
]

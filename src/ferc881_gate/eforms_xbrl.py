"""Deterministic US FERC eForms XBRL Filing (Form 1/2/6/60/714) validator."""

from __future__ import annotations

import datetime as dt
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .models import SUPPORTED_FERC_FORMS, Severity, ValidationIssue, ValidationReport

_XXE_RE = re.compile(r"<!(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)
_CID_RE = re.compile(r"^C\d{6}$")
_LEI_RE = re.compile(r"^[A-Z0-9]{18}\d{2}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_XBRLI_META_TAGS = frozenset(
    {
        "xbrl",
        "schemaRef",
        "roleRef",
        "arcroleRef",
        "context",
        "entity",
        "identifier",
        "segment",
        "period",
        "instant",
        "startDate",
        "endDate",
        "forever",
        "scenario",
        "unit",
        "measure",
        "divide",
        "unitNumerator",
        "unitDenominator",
        "footnoteLink",
    }
)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _is_valid_date(val: str) -> bool:
    if not _DATE_RE.match(val):
        return False
    try:
        dt.date.fromisoformat(val)
    except ValueError:
        return False
    return True


def _is_numeric_str(val: str) -> bool:
    try:
        float(val)
        return True
    except ValueError:
        return False


class FercEformsValidator:
    """Stateless pre-flight validator for US FERC eForms XBRL filings (Form 1/2/6/60/714)."""

    def validate_xml_file(self, path: Path | str) -> ValidationReport:
        """Validate a FERC eForms XBRL file from disk."""
        return self.validate_xml_bytes(Path(path).read_bytes())

    def validate_xml_bytes(self, payload: bytes) -> ValidationReport:
        """Validate a FERC eForms XBRL payload in memory."""
        t0 = time.perf_counter()
        issues: list[ValidationIssue] = []

        try:
            text = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            return ValidationReport(
                valid=False,
                mode="ferc_eforms_xbrl",
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="INVALID_UTF8_XML",
                        location="filing.xml",
                        message=f"XBRL payload must be valid UTF-8: {exc}",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        if _XXE_RE.search(text):
            return ValidationReport(
                valid=False,
                mode="ferc_eforms_xbrl",
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="XXE_CONSTRUCT_FORBIDDEN",
                        location="filing.xml",
                        message="XML DOCTYPE/ENTITY declarations are forbidden (CWE-611).",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        try:
            root = ET.fromstring(text)  # noqa: S314  # nosec B314
        except ET.ParseError as exc:
            return ValidationReport(
                valid=False,
                mode="ferc_eforms_xbrl",
                error_count=1,
                issues=[
                    ValidationIssue(
                        code="MALFORMED_XML",
                        location="filing.xml",
                        message=f"Failed to parse XBRL XML: {exc}",
                    )
                ],
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 3),
            )

        contexts: set[str] = set()
        units: set[str] = set()
        entity_cids: set[str] = set()
        form_type: str | None = None
        facts_checked = 0

        for child in root:
            tag = _local(child.tag)
            if tag == "context":
                cid_attr = child.attrib.get("id", "").strip()
                if not cid_attr:
                    issues.append(
                        ValidationIssue(
                            code="MISSING_CONTEXT_ID",
                            location="xbrl/context",
                            message="XBRL context element is missing required 'id' attribute.",
                        )
                    )
                else:
                    contexts.add(cid_attr)
                self._check_context(child, cid_attr or "?", entity_cids, issues)
            elif tag == "unit":
                uid_attr = child.attrib.get("id", "").strip()
                if not uid_attr:
                    issues.append(
                        ValidationIssue(
                            code="MISSING_UNIT_ID",
                            location="xbrl/unit",
                            message="XBRL unit element is missing required 'id' attribute.",
                        )
                    )
                else:
                    units.add(uid_attr)
                has_measure = any(_local(n.tag) == "measure" and (n.text or "").strip() for n in child.iter())
                if not has_measure:
                    issues.append(
                        ValidationIssue(
                            code="EMPTY_UNIT_MEASURE",
                            location=f"unit[{uid_attr}]",
                            message=f"XBRL unit '{uid_attr}' has no <measure> element.",
                        )
                    )

        for node in root.iter():
            tag = _local(node.tag)
            if tag in _XBRLI_META_TAGS or "contextRef" not in node.attrib:
                continue
            facts_checked += 1
            val = (node.text or "").strip()
            cref = node.attrib.get("contextRef", "").strip()
            if cref not in contexts:
                issues.append(
                    ValidationIssue(
                        code="ORPHAN_CONTEXT_REF",
                        location=f"fact/{tag}",
                        value=cref,
                        message=f"Fact '{tag}' references undefined contextRef '{cref}'.",
                    )
                )

            if tag in {"FormType", "FERCFormType"} and val:
                form_type = val.upper()

            uref = node.attrib.get("unitRef", "").strip()
            if uref:
                if uref not in units:
                    issues.append(
                        ValidationIssue(
                            code="ORPHAN_UNIT_REF",
                            location=f"fact/{tag}",
                            value=uref,
                            message=f"Numeric fact '{tag}' references undefined unitRef '{uref}'.",
                        )
                    )
                if val and not _is_numeric_str(val):
                    issues.append(
                        ValidationIssue(
                            code="NON_NUMERIC_UNIT_FACT",
                            location=f"fact/{tag}",
                            value=val,
                            message=f"Fact '{tag}' has unitRef='{uref}' but non-numeric value '{val}'.",
                        )
                    )
                decimals = node.attrib.get("decimals", "").strip()
                if decimals and decimals != "INF":
                    try:
                        int(decimals)
                    except ValueError:
                        issues.append(
                            ValidationIssue(
                                code="INVALID_DECIMALS_ATTR",
                                location=f"fact/{tag}",
                                value=decimals,
                                message=f"Fact '{tag}' has invalid decimals='{decimals}' (expected int or 'INF').",
                            )
                        )

        if form_type is None:
            issues.append(
                ValidationIssue(
                    code="MISSING_FERC_FORM_TYPE",
                    location="xbrl/FormType",
                    message="Filing is missing mandatory FormType fact (1, 1-F, 2, 2-A, 6, 60, or 714).",
                )
            )
        elif form_type not in SUPPORTED_FERC_FORMS:
            issues.append(
                ValidationIssue(
                    code="UNSUPPORTED_FERC_FORM",
                    location="xbrl/FormType",
                    value=form_type,
                    message=f"FormType '{form_type}' is not in supported FERC forms {sorted(SUPPORTED_FERC_FORMS)}.",
                )
            )

        if facts_checked == 0:
            issues.append(
                ValidationIssue(
                    code="NO_XBRL_FACTS",
                    location="xbrl",
                    message="XBRL filing contains zero facts with contextRef.",
                )
            )

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        error_count = sum(1 for i in issues if i.severity == Severity.ERROR)
        warning_count = sum(1 for i in issues if i.severity == Severity.WARNING)

        return ValidationReport(
            valid=error_count == 0,
            mode="ferc_eforms_xbrl",
            items_checked=facts_checked,
            error_count=error_count,
            warning_count=warning_count,
            issues=issues,
            metadata={
                "form_type": form_type,
                "contexts_count": len(contexts),
                "units_count": len(units),
                "entity_cids": sorted(entity_cids),
            },
            elapsed_ms=elapsed_ms,
        )

    def inspect_xml_bytes(self, payload: bytes) -> dict[str, Any]:
        """Inspect FERC eForms XBRL filing and return structural summary."""
        report = self.validate_xml_bytes(payload)
        return {
            "valid_xbrl": report.valid,
            "form_type": report.metadata.get("form_type"),
            "contexts_count": report.metadata.get("contexts_count", 0),
            "units_count": report.metadata.get("units_count", 0),
            "facts_count": report.items_checked,
            "entity_cids": report.metadata.get("entity_cids", []),
            "error_count": report.error_count,
        }

    @staticmethod
    def _check_context(
        ctx: ET.Element,
        cid: str,
        entity_cids: set[str],
        issues: list[ValidationIssue],
    ) -> None:
        ident_val = ""
        instant_val = ""
        start_val = ""
        end_val = ""
        has_forever = False

        for node in ctx.iter():
            tag = _local(node.tag)
            txt = (node.text or "").strip()
            if tag == "identifier":
                ident_val = txt
            elif tag == "instant":
                instant_val = txt
            elif tag == "startDate":
                start_val = txt
            elif tag == "endDate":
                end_val = txt
            elif tag == "forever":
                has_forever = True

        if not ident_val or (not _CID_RE.match(ident_val) and not _LEI_RE.match(ident_val)):
            issues.append(
                ValidationIssue(
                    code="INVALID_FERC_CID",
                    location=f"context[{cid}]/identifier",
                    value=ident_val,
                    message=f"Invalid FERC CID/LEI '{ident_val}' in context '{cid}' (expected C###### or 20-char LEI).",
                )
            )
        else:
            entity_cids.add(ident_val)

        if instant_val:
            if not _is_valid_date(instant_val):
                issues.append(
                    ValidationIssue(
                        code="INVALID_PERIOD_CHRONOLOGY",
                        location=f"context[{cid}]/instant",
                        value=instant_val,
                        message=f"Invalid ISO instant date '{instant_val}' in context '{cid}'.",
                    )
                )
        elif start_val or end_val:
            if not _is_valid_date(start_val) or not _is_valid_date(end_val) or end_val < start_val:
                issues.append(
                    ValidationIssue(
                        code="INVALID_PERIOD_CHRONOLOGY",
                        location=f"context[{cid}]/period",
                        value=f"{start_val}..{end_val}",
                        message=f"Invalid period '{start_val}'..'{end_val}' in context '{cid}'.",
                    )
                )
        elif not has_forever:
            issues.append(
                ValidationIssue(
                    code="MISSING_CONTEXT_PERIOD",
                    location=f"context[{cid}]/period",
                    message=f"Context '{cid}' is missing instant, startDate/endDate, or forever.",
                )
            )

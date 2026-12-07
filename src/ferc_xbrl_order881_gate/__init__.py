"""US FERC eForms XBRL & FERC Order 881 TROLIE AAR Pre-Flight Gate."""

from .eforms_xbrl import FercEformsValidator
from .license_guard import LicenseStatus, check_license, require_pro_license
from .models import FERC_RULES, SUPPORTED_FERC_FORMS, RuleSpec, Severity, ValidationIssue, ValidationReport
from .order881_trolie import MIN_ORDER881_HORIZON_HOURS, Order881TrolieValidator, validate_temperature_curve

__all__ = [
    "FERC_RULES",
    "MIN_ORDER881_HORIZON_HOURS",
    "SUPPORTED_FERC_FORMS",
    "FercEformsValidator",
    "LicenseStatus",
    "Order881TrolieValidator",
    "RuleSpec",
    "Severity",
    "ValidationIssue",
    "ValidationReport",
    "check_license",
    "require_pro_license",
    "validate_temperature_curve",
]

__version__ = "1.0.0"

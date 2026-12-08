
import re


EVIDENCE_LABELS = {
    "member_eligibility": "member eligibility",
    "medical_necessity": "medical necessity",
    "provider_network": "provider network",
    "prior_authorisation": "prior authorisation",
}


def validate_patient_output(report, explanation):
    """Check essential patient explanation safety requirements."""

    errors = []

    if not isinstance(explanation, str) or not explanation.strip():
        return {
            "valid": False,
            "errors": ["Patient explanation is empty."],
        }

    determination = report.get("coverage_determination")

    if not determination or determination not in explanation:
        errors.append("Coverage determination is missing.")

    if report.get("human_review_required") is True:
        if "Human review required: Yes" not in explanation:
            errors.append("Human review requirement is missing.")

    verification = report.get("claim_evidence_verification") or {}
    checks = verification.get("checks") or {}

    for evidence_type, result in checks.items():
        if result.get("status") == "MISSING":
            label = EVIDENCE_LABELS.get(
                evidence_type,
                evidence_type.replace("_", " "),
            )

            if label.lower() not in explanation.lower():
                errors.append(
                    f"Missing verification element: {evidence_type}"
                )

    if re.search(r"\b(?:POL|CHUNK_POL)\d+\b", explanation):
        errors.append("Internal policy identifier exposed.")

    if re.search(r"\bPLN-\d+\b", explanation):
        errors.append("Internal plan identifier exposed.")

    if re.search(
        r"\b(?:member_eligibility|medical_necessity|"
        r"provider_network|prior_authorisation)\b",
        explanation,
    ):
        errors.append("Internal evidence field name exposed.")

    if re.search(
        r"\b(?:has been sent|has been assigned|"
        r"has been escalated)\s+"
        r"(?:for|to)\s+(?:a\s+)?(?:human\s+)?review",
        explanation,
        flags=re.IGNORECASE,
    ):
        errors.append("Unverified review workflow statement.")

    return {
        "valid": not errors,
        "errors": errors,
    }

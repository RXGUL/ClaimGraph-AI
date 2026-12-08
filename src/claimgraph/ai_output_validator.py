
import re


def validate_ai_output(report, explanation):
    """Check basic consistency between AI text and source evidence."""

    errors = []

    if not explanation or not explanation.strip():
        errors.append("AI explanation is empty.")
        return {"valid": False, "errors": errors}

    expected_status = report.get("coverage_determination")

    if expected_status and expected_status not in explanation:
        errors.append(
            "Coverage determination is missing from AI explanation."
        )

    evidence = report.get("policy_evidence") or {}
    allowed_ids = {
        item["document_id"]
        for item in evidence.get("evidence", [])
        if item.get("document_id")
    }

    cited_ids = set(re.findall(r"\bPOL\d{3,}\b", explanation))

    unknown_ids = cited_ids - allowed_ids

    if unknown_ids:
        errors.append(
            f"Unknown policy citations: {sorted(unknown_ids)}"
        )

    sufficiency = report.get("evidence_sufficiency") or {}

    if sufficiency.get("status") == "INSUFFICIENT_EVIDENCE":
        if "human review" not in explanation.lower():
            errors.append(
                "Human review recommendation is missing."
            )

    return {
        "valid": not errors,
        "errors": errors,
    }

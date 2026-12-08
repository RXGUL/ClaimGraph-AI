
"""Claim-level evidence verification for synthetic claims."""

from datetime import date


REQUIRED_CHECKS = (
    "member_eligibility",
    "medical_necessity",
    "provider_network",
    "prior_authorisation",
)


def verify_claim_evidence(claim_id, service_date, evidence):
    """Verify supplied synthetic claim-level evidence.

    This does not determine insurance coverage.
    """

    if isinstance(service_date, str):
        service_date = date.fromisoformat(service_date)

    if not isinstance(service_date, date):
        raise ValueError("Invalid service date.")

    if not isinstance(evidence, dict):
        raise ValueError("Evidence must be a dictionary.")

    results = {}

    for check in REQUIRED_CHECKS:
        record = evidence.get(check)

        if not isinstance(record, dict):
            results[check] = {
                "status": "MISSING",
                "reason": "No structured evidence supplied.",
            }
            continue

        if record.get("claim_id") != claim_id:
            results[check] = {
                "status": "UNVERIFIED",
                "reason": "Evidence claim ID does not match.",
            }
            continue

        if record.get("service_date") != service_date.isoformat():
            results[check] = {
                "status": "UNVERIFIED",
                "reason": "Evidence service date does not match.",
            }
            continue

        if record.get("verified") is not True:
            results[check] = {
                "status": "UNVERIFIED",
                "reason": "Evidence has not been verified.",
            }
            continue

        results[check] = {
            "status": "VERIFIED",
            "reason": "Structured evidence marked as verified.",
        }

    all_verified = all(
        item["status"] == "VERIFIED"
        for item in results.values()
    )

    return {
        "claim_id": claim_id,
        "checks": results,
        "all_evidence_verified": all_verified,
        "coverage_determination": "NOT_VERIFIED",
        "human_review_required": True,
    }

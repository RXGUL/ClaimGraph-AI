
"""Assess whether a synthetic claim has sufficient evidence."""

REQUIRED_EVIDENCE = {
    "THERAPY": [
        "member_eligibility",
        "medical_necessity",
        "provider_network",
        "prior_authorisation",
    ],
    "IMAGING": [
        "member_eligibility",
        "medical_necessity",
        "prior_authorisation",
    ],
    "SURGERY": [
        "member_eligibility",
        "medical_necessity",
        "prior_authorisation",
    ],
}


def assess_evidence_sufficiency(procedure_category, evidence):
    """
    Evaluate evidence completeness.

    evidence is a dictionary containing verification statuses.
    True = verified, False = not satisfied,
    None or missing = unknown.
    """

    required = REQUIRED_EVIDENCE.get(procedure_category)

    if required is None:
        return {
            "status": "UNKNOWN_CATEGORY",
            "missing_evidence": [],
            "failed_evidence": [],
            "verified_evidence": [],
        }

    missing = []
    failed = []
    verified = []

    for item in required:
        value = evidence.get(item)

        if value is True:
            verified.append(item)
        elif value is False:
            failed.append(item)
        else:
            missing.append(item)

    if failed:
        status = "REQUIRES_REVIEW"
    elif missing:
        status = "INSUFFICIENT_EVIDENCE"
    else:
        status = "EVIDENCE_COMPLETE"

    return {
        "status": status,
        "missing_evidence": missing,
        "failed_evidence": failed,
        "verified_evidence": verified,
    }
